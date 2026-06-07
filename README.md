# PFO3 — Sistema distribuido con sockets

## Descripción

Sistema distribuido por consola que recibe tareas de un cliente, las procesa a través de workers y guarda los resultados en una base de datos.

```
client.py → (TCP) → server.py :9000 → RabbitMQ (cola "tareas")
                                                ↓
                                           worker.py
                                                ↓
                                  RabbitMQ (cola "resultados")
                                                ↓
                              server.py → PostgreSQL → client.py
```

Con Nginx instalado, el cliente puede conectarse al puerto 8000 y Nginx se encarga de redirigir al servidor:

```
client.py → Nginx :8000 → server.py :9000
```

## Tareas disponibles

| Tarea | Parámetros | Descripción |
|---|---|---|
| `suma` | dos números | Suma ambos números |
| `resta` | dos números | Resta el segundo al primero |
| `hash` | texto | Devuelve el SHA-256 del texto |
| `reverso` | texto | Devuelve el texto al revés |

## Requisitos

- Python 3.10+
- PostgreSQL
- RabbitMQ

## Instalación

### 1. Dependencias Python

```bash
pip install -r requirements.txt
```

### 2. PostgreSQL

```bash
# Ubuntu/Debian
sudo apt install postgresql
sudo systemctl start postgresql

```

Crear la base de datos y la tabla:

```bash
createdb tareas_db
psql -d tareas_db -f schema.sql
```

### 3. RabbitMQ

```bash
# Ubuntu/Debian
sudo apt install rabbitmq-server
sudo systemctl start rabbitmq-server

```

### 4. Nginx (opcional)

```bash
# Ubuntu/Debian
sudo apt install nginx-extras
sudo cp nginx.conf /etc/nginx/nginx.conf
sudo systemctl start nginx
```

Si usás Nginx, cambiar en `client.py`:
```python
PORT = 8000
```

## Ejecución

Abrir tres terminales:

**Terminal 1 — servidor:**
```bash
python server.py
```

**Terminal 2 — worker:**
```bash
python worker.py
```

**Terminal 3 — cliente:**
```bash
python client.py
```

Se pueden correr múltiples workers en paralelo abriendo más terminales y ejecutando `python worker.py` en cada una.

## Ejemplo de uso

```
***** Cliente de tareas *****
Opciones: suma, resta, hash, reverso, salir

¿Qué querés hacer? suma
  Primer número: 10
  Segundo número: 5
Resultado: 15.0

¿Qué querés hacer? reverso
  Texto: hola mundo
Resultado: odnum aloh

¿Qué querés hacer? salir
¡Hasta luego!
```

## Consultas a la base de datos

Ver `examples_db.txt` para ejemplos de consultas. Para ejecutarlas:

```bash
psql -d tareas_db -c "SELECT * FROM tareas"
```