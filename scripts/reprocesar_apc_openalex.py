"""
Re-procesa con la API de OpenAlex solo las revistas que tienen apc_usd
pero les falta apc_moneda. Usa fetch_metrics() + save() para repoblar
apc_moneda y apc_precio (y refrescar el resto de campos).

Idempotente: el WHERE filtra apc_moneda IS NULL, asi que registros ya
procesados no se vuelven a tocar. Se puede interrumpir y reanudar.

Uso:
    python scripts/reprocesar_apc_openalex.py --dry-run        # solo cuenta
    python scripts/reprocesar_apc_openalex.py --limit 20       # prueba con 20
    python scripts/reprocesar_apc_openalex.py                  # todo
"""
import argparse
import logging
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import psycopg2  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

from adapters.outbound.database.postgresql_unit_of_work import (  # noqa: E402
    PostgreSQLUnitOfWorkFactory,
)
from adapters.outbound.external_sources.openalex_adapter import OpenAlexAdapter  # noqa: E402


def configurar_logger() -> logging.Logger:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )
    return logging.getLogger("reprocesar_apc")


SQL_PENDIENTES = """
SELECT openalex_id, display_name
FROM openalex_records
WHERE apc_usd IS NOT NULL
  AND apc_moneda IS NULL
ORDER BY id
"""


def listar_pendientes(dsn: str, limit: int | None):
    sql = SQL_PENDIENTES
    if limit:
        sql = sql + f" LIMIT {int(limit)}"
    conn = psycopg2.connect(dsn, options="-c client_encoding=UTF8")
    try:
        with conn.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()
    finally:
        conn.close()


def reprocesar(
    pendientes: list,
    uow_factory: PostgreSQLUnitOfWorkFactory,
    adapter: OpenAlexAdapter,
    log: logging.Logger,
) -> tuple[int, int, int]:
    ok = err = sin_datos = 0
    total = len(pendientes)
    for i, (openalex_id, display_name) in enumerate(pendientes, start=1):
        journal_url = f"https://openalex.org/{openalex_id}"
        try:
            details = adapter.fetch_metrics(journal_url)
            if not details:
                sin_datos += 1
                log.warning(f"({i}/{total}) sin datos: {openalex_id}")
                continue
            with uow_factory() as uow:
                saved = uow.openalex.save(details)
                if not saved:
                    err += 1
                    log.error(f"({i}/{total}) save fallido: {openalex_id}")
                    continue
            ok += 1
            if i % 50 == 0 or i == total:
                log.info(
                    f"({i}/{total}) {display_name} | ok={ok} err={err} sin_datos={sin_datos}"
                )
        except KeyboardInterrupt:
            log.warning("interrumpido por usuario; estado parcial preservado")
            break
        except Exception as exc:
            err += 1
            log.error(f"({i}/{total}) error en {openalex_id}: {exc}")
            time.sleep(1)  # backoff suave tras un error
    return ok, err, sin_datos


def main() -> int:
    parser = argparse.ArgumentParser(description="Re-ETL OpenAlex para apc_moneda")
    parser.add_argument("--dry-run", action="store_true", help="solo cuenta pendientes")
    parser.add_argument("--limit", type=int, default=None, help="procesar solo N revistas")
    args = parser.parse_args()

    log = configurar_logger()
    load_dotenv(ROOT / ".env")
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        log.error("DATABASE_URL no esta definido en .env")
        return 2

    log.info("listando registros pendientes...")
    pendientes = listar_pendientes(dsn, args.limit)
    log.info(f"pendientes a reprocesar: {len(pendientes)}")
    if not pendientes:
        log.info("nada por hacer.")
        return 0

    if args.dry_run:
        for openalex_id, display_name in pendientes[:10]:
            log.info(f"  sample: {openalex_id} - {display_name}")
        if len(pendientes) > 10:
            log.info(f"  ... y {len(pendientes) - 10} mas")
        return 0

    log.info("inicio re-ETL OpenAlex (puede tardar varias horas)")
    uow_factory = PostgreSQLUnitOfWorkFactory()
    adapter = OpenAlexAdapter()

    inicio = time.time()
    ok, err, sin_datos = reprocesar(pendientes, uow_factory, adapter, log)
    elapsed = time.time() - inicio

    log.info(
        f"finalizado en {elapsed/60:.1f} min | ok={ok} err={err} sin_datos={sin_datos}"
    )
    return 0 if err == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
