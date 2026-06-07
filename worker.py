import pika
import json
import hashlib
import os

RABBIT_URL = os.getenv("RABBIT_URL", "amqp://guest:guest@localhost/")


def procesar(tipo, datos):
    if tipo == "suma":
        return {"resultado": datos.get("a", 0) + datos.get("b", 0)}
    elif tipo == "resta":
        return {"resultado": datos.get("a", 0) - datos.get("b", 0)}
    elif tipo == "hash":
        texto = datos.get("texto", "")
        return {"resultado": hashlib.sha256(texto.encode()).hexdigest()}
    elif tipo == "reverso":
        texto = datos.get("texto", "")
        return {"resultado": texto[::-1]}
    else:
        return {"error": f"tipo desconocido: {tipo}"}


conn = pika.BlockingConnection(pika.URLParameters(RABBIT_URL))
ch   = conn.channel()

ch.queue_declare(queue="tareas",     durable=True)
ch.queue_declare(queue="resultados", durable=True)
ch.basic_qos(prefetch_count=1)

print("Worker esperando tareas...")


def on_message(ch, method, props, body):
    data     = json.loads(body)
    tarea_id = data["tarea_id"]
    tipo     = data["tipo"]
    datos    = data["datos"]

    print(f"Procesando tarea {tarea_id[:8]}: tipo={tipo} datos={datos}")

    resultado = procesar(tipo, datos)
    resultado["tarea_id"] = tarea_id

    ch.basic_publish(
        exchange="",
        routing_key="resultados",
        body=json.dumps(resultado),
        properties=pika.BasicProperties(delivery_mode=2),
    )

    ch.basic_ack(delivery_tag=method.delivery_tag)
    print(f"  Resultado publicado: {resultado}")


ch.basic_consume(queue="tareas", on_message_callback=on_message)
ch.start_consuming()