CREATE TABLE IF NOT EXISTS tareas (
    id         SERIAL PRIMARY KEY,
    tarea_id   TEXT NOT NULL,
    tipo       TEXT NOT NULL,
    resultado  JSONB,
    creado_en  TIMESTAMPTZ DEFAULT NOW()
);