"""
Diagnostico puntual: toma un openalex_id de la BD que tenga apc_usd,
llama a la API y muestra que campos relacionados con APC vienen.

Uso:
    python scripts/diagnosticar_openalex_apc.py
"""
import json
import logging
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import psycopg2  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

from adapters.outbound.external_sources.openalex_adapter import OpenAlexAdapter  # noqa: E402


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    log = logging.getLogger("diag_apc")

    load_dotenv(ROOT / ".env")
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        log.error("DATABASE_URL no esta definido")
        return 2

    conn = psycopg2.connect(dsn, options="-c client_encoding=UTF8")
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT openalex_id, display_name
                FROM public.openalex_records
                WHERE apc_usd IS NOT NULL AND apc_moneda IS NULL
                LIMIT 1
                """
            )
            row = cur.fetchone()
    finally:
        conn.close()

    if not row:
        log.warning("no hay registros pendientes para diagnosticar")
        return 0

    openalex_id, display_name = row
    log.info(f"diagnosticando: {openalex_id} ({display_name})")

    adapter = OpenAlexAdapter()
    details = adapter.fetch_metrics(f"https://openalex.org/{openalex_id}")
    if not details:
        log.error("la API devolvio vacio")
        return 1

    log.info("==> claves de nivel raiz relacionadas con APC:")
    for k, v in details.items():
        if "apc" in k.lower():
            log.info(f"  {k!r} -> {json.dumps(v, ensure_ascii=False)[:200]}")

    log.info("==> raw_data parcial (primeras 800 chars):")
    log.info(json.dumps(details, ensure_ascii=False)[:800])
    return 0


if __name__ == "__main__":
    sys.exit(main())
