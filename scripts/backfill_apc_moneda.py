"""
Rellena openalex_records.apc_moneda y apc_precio desde raw_data->'apc_list'.

Sin llamadas al API: la data ya esta guardada en la columna JSONB raw_data
(se persiste el journal completo en cada save). Este script extrae
'currency' y 'value' de apc_list y los copia a las columnas dedicadas.

Uso:
    python scripts/backfill_apc_moneda.py             # ejecuta el UPDATE
    python scripts/backfill_apc_moneda.py --dry-run   # solo cuenta, no escribe
"""
import argparse
import logging
import os
import sys
from pathlib import Path

import psycopg2
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent


def configurar_logger() -> logging.Logger:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )
    return logging.getLogger("backfill_apc_moneda")


SQL_DIAGNOSTICO = """
SELECT
    COUNT(*) FILTER (WHERE apc_usd IS NOT NULL) AS con_apc_usd,
    COUNT(*) FILTER (WHERE apc_usd IS NOT NULL AND apc_moneda IS NULL) AS sin_moneda,
    COUNT(*) FILTER (WHERE apc_usd IS NOT NULL AND apc_precio IS NULL) AS sin_precio,
    COUNT(*) FILTER (
        WHERE apc_usd IS NOT NULL
          AND raw_data->'apc_list'->>'currency' IS NOT NULL
          AND (apc_moneda IS NULL OR apc_precio IS NULL)
    ) AS rellenables
FROM openalex_records;
"""

SQL_BACKFILL = """
UPDATE openalex_records
SET apc_moneda = raw_data->'apc_list'->>'currency',
    apc_precio = NULLIF(raw_data->'apc_list'->>'value', '')::numeric
WHERE apc_usd IS NOT NULL
  AND raw_data->'apc_list'->>'currency' IS NOT NULL
  AND (apc_moneda IS NULL OR apc_precio IS NULL);
"""


def ejecutar(dry_run: bool, log: logging.Logger) -> int:
    load_dotenv(ROOT / ".env")
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        log.error("DATABASE_URL no esta definido en .env")
        return 2

    log.info("conectando a la BD...")
    conn = None
    try:
        conn = psycopg2.connect(dsn, options="-c client_encoding=UTF8")
        with conn.cursor() as cur:
            cur.execute(SQL_DIAGNOSTICO)
            con_apc_usd, sin_moneda, sin_precio, rellenables = cur.fetchone()
            log.info(f"registros con apc_usd:            {con_apc_usd}")
            log.info(f"  sin apc_moneda:                 {sin_moneda}")
            log.info(f"  sin apc_precio:                 {sin_precio}")
            log.info(f"  rellenables desde raw_data:     {rellenables}")

            if rellenables == 0:
                log.info("nada que rellenar. salida.")
                return 0

            if dry_run:
                log.info("dry-run: no se ejecuta UPDATE")
                return 0

            log.info("ejecutando UPDATE...")
            cur.execute(SQL_BACKFILL)
            log.info(f"filas actualizadas: {cur.rowcount}")
            conn.commit()

            cur.execute(SQL_DIAGNOSTICO)
            _, sin_moneda, sin_precio, rellenables = cur.fetchone()
            log.info(f"post-update -> sin moneda: {sin_moneda}, sin precio: {sin_precio}, pendientes: {rellenables}")
        return 0
    except psycopg2.Error as err:
        log.error(f"error en BD: {err}")
        if conn is not None:
            conn.rollback()
        return 1
    finally:
        if conn is not None:
            conn.close()
            log.info("conexion cerrada")


def main() -> int:
    parser = argparse.ArgumentParser(description="Backfill de apc_moneda/apc_precio desde raw_data")
    parser.add_argument("--dry-run", action="store_true", help="solo imprime conteos, no escribe")
    args = parser.parse_args()
    return ejecutar(args.dry_run, configurar_logger())


if __name__ == "__main__":
    sys.exit(main())
