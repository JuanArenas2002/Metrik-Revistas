"""
Aplica scripts/indexes_filtrar.sql sobre la BD definida en DATABASE_URL (.env).

Uso:
    python scripts/aplicar_indexes.py
    python scripts/aplicar_indexes.py --file scripts/indexes_filtrar.sql
    python scripts/aplicar_indexes.py --analyze   (ejecuta ANALYZE al final)
"""
import argparse
import logging
import os
import sys
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SQL = ROOT / "scripts" / "indexes_filtrar.sql"

TABLAS_ANALYZE = [
    "scimago_records",
    "scimago_anual",
    "scimago_revista_area",
    "latindex_records",
    "doaj_records",
    "scopus_excelmar",
    "scopus_coverage",
    "openalex_records",
    "revista_issn_index",
    "revista_asjc",
    "asjc_qs_subject",
    "qs_subject_broad",
]


def configurar_logger() -> logging.Logger:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )
    return logging.getLogger("aplicar_indexes")


def aplicar(sql_path: Path, ejecutar_analyze: bool, log: logging.Logger) -> int:
    load_dotenv(ROOT / ".env")
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        log.error("DATABASE_URL no esta definido en .env")
        return 2

    if not sql_path.exists():
        log.error(f"archivo SQL no encontrado: {sql_path}")
        return 2

    sql = sql_path.read_text(encoding="utf-8")
    log.info(f"conectando a la BD...")
    conn = None
    try:
        conn = psycopg2.connect(dsn, options="-c client_encoding=UTF8")
        conn.autocommit = True  # CREATE INDEX corre fuera de transaccion explicita
        with conn.cursor() as cur:
            log.info(f"ejecutando {sql_path.name} ({len(sql)} bytes)")
            cur.execute(sql)
            log.info("indexes aplicados correctamente")

            if ejecutar_analyze:
                for tabla in TABLAS_ANALYZE:
                    log.info(f"ANALYZE {tabla}")
                    try:
                        cur.execute(f"ANALYZE {tabla}")
                    except psycopg2.Error as err:
                        log.warning(f"  no se pudo analizar {tabla}: {err}")
                log.info("ANALYZE completado")
        return 0
    except psycopg2.Error as err:
        log.error(f"error ejecutando SQL: {err}")
        return 1
    finally:
        if conn is not None:
            conn.close()
            log.info("conexion cerrada")


def main() -> int:
    parser = argparse.ArgumentParser(description="Aplica indexes de /revistas/filtrar")
    parser.add_argument(
        "--file",
        default=str(DEFAULT_SQL),
        help=f"ruta al archivo SQL (default: {DEFAULT_SQL.relative_to(ROOT)})",
    )
    parser.add_argument(
        "--analyze",
        action="store_true",
        help="ejecuta ANALYZE sobre tablas relevantes despues de crear los indexes",
    )
    args = parser.parse_args()

    log = configurar_logger()
    return aplicar(Path(args.file), args.analyze, log)


if __name__ == "__main__":
    sys.exit(main())
