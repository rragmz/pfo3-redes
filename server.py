import socket
import threading
import json
import uuid
import pika
import psycopg2
import os

DB = {
    "host":     os.getenv("DB_HOST", "localhost"),
    "port":     os.getenv("DB_PORT", 5432),
    "dbname":   os.getenv("DB_NAME", "tareas_db"),
    "user":     os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASS", "postgres"),
}

RABBIT_URL = os.getenv("RABBIT_URL", "amqp://guest:guest@localhost/")

# Resultados pendientes: tarea_id -> (evento, resultado)
pendientes = {}
lock = threading.Lock()


def get_rabbit():
    conn = pika.BlockingConnection(pika.URLParameters(RABBIT_URL))
    return conn, conn.channel()


def publicar_tarea(tarea_id, tipo, datos):
    """Publica la tarea en la cola de RabbitMQ."""
    _, ch = get_rabbit()
    ch.queue_declare(queue="tareas", durable=True)
    ch.basic_publish(
        exchange="",
        routing_key="tareas",
        body=json.dumps({"tarea_id": tarea_id, "tipo": tipo, "datos": datos}),
        properties=pika.BasicProperties(delivery_mode=2),
    )
    print(f"Tarea {tarea_id[:8]} publicada en RabbitMQ")


def escuchar_resultados():
    _, ch = get_rabbit()
    ch.queue_declare(queue="resultados", durable=True)

    def on_message(ch, method, props, body):
        data = json.loads(body)
        tarea_id = data["tarea_id"]
        with lock:
            if tarea_id in pendientes:
                pendientes[tarea_id]["resultado"] = data
                pendientes[tarea_id]["evento"].set()
        ch.basic_ack(delivery_tag=method.delivery_tag)

    ch.basic_consume(queue="resultados", on_message_callback=on_message)
    ch.start_consuming()


def guardar_en_postgres(tarea_id, tipo, resultado):
    try:
        conn = psycopg2.connect(**DB)
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO tareas (tarea_id, tipo, resultado) VALUES (%s, %s, %s)",
            (tarea_id, tipo, json.dumps(resultado))
        )
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        print(f"[BD] Error: {e}")


def manejar_cliente(conn, addr):
    with conn:
        datos = conn.recv(4096).decode()
        tarea = json.loads(datos)

        tarea_id = str(uuid.uuid4())
        tipo     = tarea.get("tipo")
        datos    = tarea.get("datos", {})

        print(f"[{addr[1]}] tarea recibida: tipo={tipo} datos={datos}")

        # Registrar evento para esperar el resultado
        evento = threading.Event()
        with lock:
            pendientes[tarea_id] = {"evento": evento, "resultado": None}

        # Publicar en RabbitMQ
        publicar_tarea(tarea_id, tipo, datos)

        # Esperar resultado del worker (máx 15 segundos)
        evento.wait(timeout=15)

        with lock:
            info = pendientes.pop(tarea_id, {})

        resultado = info.get("resultado", {"error": "timeout"})
        conn.sendall(json.dumps(resultado).encode())

        guardar_en_postgres(tarea_id, tipo, resultado)
        print(f"[{addr[1]}] resultado enviado: {resultado}")


# Arrancar hilo que escucha resultados
threading.Thread(target=escuchar_resultados, daemon=True).start()

# Servidor TCP
srv = socket.socket()
srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
srv.bind(("localhost", 9000))
srv.listen()
print("Servidor escuchando en puerto 9000...")

while True:
    conn, addr = srv.accept()
    threading.Thread(target=manejar_cliente, args=(conn, addr)).start()