import os
import psycopg

def db():
    url = os.environ.get("DATABASE_URL")

    if not url:
        raise RuntimeError("Falta configurar DATABASE_URL en Render")

    return psycopg.connect(url, row_factory=psycopg.rows.dict_row)

