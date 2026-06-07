import socket
import json

# Si se usa Nginx, cambiar el puerto a 8000
HOST = "localhost"
PORT = 9000


def enviar(tarea):
    with socket.create_connection((HOST, PORT)) as s:
        s.sendall(json.dumps(tarea).encode())
        respuesta = s.recv(4096).decode()
        return json.loads(respuesta)


print("***** Cliente de tareas *****")
print("Opciones: suma, resta, hash, reverso, salir")

while True:
    tipo = input("\n¿Qué querés hacer? ").strip().lower()

    if tipo == "salir":
        print("¡Hasta luego!")
        break

    elif tipo in ("suma", "resta"):
        a = float(input("  Primer número: "))
        b = float(input("  Segundo número: "))
        tarea = {"tipo": tipo, "datos": {"a": a, "b": b}}

    elif tipo in ("hash", "reverso"):
        texto = input("  Texto: ")
        tarea = {"tipo": tipo, "datos": {"texto": texto}}

    else:
        print("  Opción no válida.")
        continue

    respuesta = enviar(tarea)
    print(f"Resultado: {respuesta.get('resultado', respuesta.get('error'))}")