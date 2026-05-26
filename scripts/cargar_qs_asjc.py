"""
Carga el catalogo QS / ASJC y construye la tabla puente revista_asjc.

Crea (idempotente):
  - qs_broad_faculty_area (id, nombre UNIQUE)              5 filas
  - qs_subject_area       (id, nombre UNIQUE)             56 filas
  - asjc_classification   (asjc_code CHAR(4) PK,          333 filas
                           asjc_subject_name)
  - qs_subject_broad      (qs_subject_id, broad_id)       N:M (~64)
  - asjc_qs_subject       (asjc_code, qs_subject_id)      N:M (388)
  - revista_asjc          (source_id, asjc_code)          puente con
                                                          scopus_excelmar

Fuente: scripts/data/asjc_qs_classifications.json
        scopus_excelmar.asjc_codes (string separado por ';')

Uso:
    python scripts/cargar_qs_asjc.py
    python scripts/cargar_qs_asjc.py --skip-revista-asjc
    python scripts/cargar_qs_asjc.py --reset-revista-asjc
"""
import argparse
import json
import logging
import os
import sys
from pathlib import Path

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
JSON_PATH = ROOT / "scripts" / "data" / "asjc_qs_classifications.json"

DDL = """
CREATE TABLE IF NOT EXISTS qs_broad_faculty_area (
    id      SERIAL PRIMARY KEY,
    nombre  VARCHAR(100) UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS qs_subject_area (
    id      SERIAL PRIMARY KEY,
    nombre  VARCHAR(200) UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS asjc_classification (
    asjc_code           CHAR(4) PRIMARY KEY,
    asjc_subject_name   VARCHAR(200) NOT NULL
);

CREATE TABLE IF NOT EXISTS qs_subject_broad (
    qs_subject_id   INTEGER NOT NULL REFERENCES qs_subject_area(id) ON DELETE CASCADE,
    broad_id        INTEGER NOT NULL REFERENCES qs_broad_faculty_area(id) ON DELETE CASCADE,
    PRIMARY KEY (qs_subject_id, broad_id)
);

CREATE TABLE IF NOT EXISTS asjc_qs_subject (
    asjc_code       CHAR(4) NOT NULL REFERENCES asjc_classification(asjc_code) ON DELETE CASCADE,
    qs_subject_id   INTEGER NOT NULL REFERENCES qs_subject_area(id) ON DELETE CASCADE,
    PRIMARY KEY (asjc_code, qs_subject_id)
);

CREATE TABLE IF NOT EXISTS revista_asjc (
    source_id   VARCHAR(50) NOT NULL REFERENCES scopus_excelmar(source_id) ON DELETE CASCADE,
    asjc_code   CHAR(4) NOT NULL REFERENCES asjc_classification(asjc_code) ON DELETE CASCADE,
    PRIMARY KEY (source_id, asjc_code)
);

CREATE INDEX IF NOT EXISTS idx_qs_subject_broad_broad
    ON qs_subject_broad (broad_id);
CREATE INDEX IF NOT EXISTS idx_asjc_qs_subject_subject
    ON asjc_qs_subject (qs_subject_id);
CREATE INDEX IF NOT EXISTS idx_revista_asjc_code
    ON revista_asjc (asjc_code);
"""

# Llena revista_asjc desde scopus_excelmar.asjc_codes (formato "1234; 5678; ...").
# Filtra contra asjc_classification para descartar codigos que no esten en el catalogo.
INSERT_REVISTA_ASJC = """
INSERT INTO revista_asjc (source_id, asjc_code)
SELECT DISTINCT
    se.source_id,
    LPAD(TRIM(code), 4, '0') AS asjc_code
FROM scopus_excelmar se,
     LATERAL unnest(string_to_array(se.asjc_codes, ';')) AS code
WHERE se.asjc_codes IS NOT NULL
  AND TRIM(code) ~ '^[0-9]+$'
  AND LPAD(TRIM(code), 4, '0') IN (SELECT asjc_code FROM asjc_classification)
ON CONFLICT DO NOTHING
"""


def configurar_logger() -> logging.Logger:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )
    return logging.getLogger("cargar_qs_asjc")


def leer_filas(log: logging.Logger) -> list[dict]:
    if not JSON_PATH.exists():
        log.error(f"JSON no encontrado: {JSON_PATH}")
        sys.exit(2)
    with JSON_PATH.open(encoding="utf-8") as f:
        raw = json.load(f)
    # La primera fila del JSON son los encabezados ("0":"QS Broad Faculty Area", ...).
    filas = []
    for row in raw[1:]:
        broad = (row.get("0") or "").strip()
        qs_subject = (row.get("1") or "").strip()
        asjc_name = (row.get("2") or "").strip()
        asjc_code_raw = (row.get("3") or "").strip()
        if not (broad and qs_subject and asjc_name and asjc_code_raw):
            continue
        if not asjc_code_raw.isdigit():
            continue
        filas.append({
            "broad": broad,
            "qs_subject": qs_subject,
            "asjc_name": asjc_name,
            "asjc_code": asjc_code_raw.zfill(4),
        })
    log.info(f"filas validas en JSON: {len(filas)}")
    return filas


def cargar_catalogos(cur, filas: list[dict], log: logging.Logger) -> None:
    broads = sorted({f["broad"] for f in filas})
    qs_subjects = sorted({f["qs_subject"] for f in filas})

    psycopg2.extras.execute_values(
        cur,
        "INSERT INTO qs_broad_faculty_area (nombre) VALUES %s ON CONFLICT (nombre) DO NOTHING",
        [(b,) for b in broads],
    )
    psycopg2.extras.execute_values(
        cur,
        "INSERT INTO qs_subject_area (nombre) VALUES %s ON CONFLICT (nombre) DO NOTHING",
        [(s,) for s in qs_subjects],
    )
    log.info(f"  catalogos base: broad={len(broads)}, qs_subject={len(qs_subjects)}")

    # Mapeos nombre -> id
    cur.execute("SELECT id, nombre FROM qs_broad_faculty_area")
    broad_id = {nombre: id for id, nombre in cur.fetchall()}
    cur.execute("SELECT id, nombre FROM qs_subject_area")
    qs_subject_id = {nombre: id for id, nombre in cur.fetchall()}

    # ASJC classification: deduplicar por code, conservar primer asjc_name visto.
    asjc_unique: dict[str, str] = {}
    for f in filas:
        asjc_unique.setdefault(f["asjc_code"], f["asjc_name"])
    psycopg2.extras.execute_values(
        cur,
        """
        INSERT INTO asjc_classification (asjc_code, asjc_subject_name)
        VALUES %s
        ON CONFLICT (asjc_code) DO UPDATE
        SET asjc_subject_name = EXCLUDED.asjc_subject_name
        """,
        [(code, nombre) for code, nombre in asjc_unique.items()],
    )
    log.info(f"  asjc_classification: {len(asjc_unique)} codigos")

    # qs_subject_broad (N:M)
    qs_broad_pairs = {
        (qs_subject_id[f["qs_subject"]], broad_id[f["broad"]]) for f in filas
    }
    psycopg2.extras.execute_values(
        cur,
        "INSERT INTO qs_subject_broad (qs_subject_id, broad_id) VALUES %s ON CONFLICT DO NOTHING",
        list(qs_broad_pairs),
    )
    log.info(f"  qs_subject_broad: {len(qs_broad_pairs)} pares")

    # asjc_qs_subject (N:M)
    asjc_qs_pairs = {(f["asjc_code"], qs_subject_id[f["qs_subject"]]) for f in filas}
    psycopg2.extras.execute_values(
        cur,
        "INSERT INTO asjc_qs_subject (asjc_code, qs_subject_id) VALUES %s ON CONFLICT DO NOTHING",
        list(asjc_qs_pairs),
    )
    log.info(f"  asjc_qs_subject: {len(asjc_qs_pairs)} pares")


def llenar_revista_asjc(cur, log: logging.Logger, reset: bool) -> None:
    if reset:
        log.info("  TRUNCATE revista_asjc")
        cur.execute("TRUNCATE revista_asjc")
    cur.execute(INSERT_REVISTA_ASJC)
    cur.execute("SELECT COUNT(*) FROM revista_asjc")
    total = cur.fetchone()[0]
    log.info(f"  revista_asjc: {total} filas totales")


def main() -> int:
    parser = argparse.ArgumentParser(description="Carga catalogo QS/ASJC y tabla puente revista_asjc")
    parser.add_argument(
        "--skip-revista-asjc",
        action="store_true",
        help="solo crea/actualiza catalogos QS/ASJC, no toca revista_asjc",
    )
    parser.add_argument(
        "--reset-revista-asjc",
        action="store_true",
        help="hace TRUNCATE de revista_asjc antes de poblarla",
    )
    args = parser.parse_args()

    log = configurar_logger()
    load_dotenv(ROOT / ".env")
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        log.error("DATABASE_URL no esta definido en .env")
        return 2

    filas = leer_filas(log)

    conn = None
    try:
        conn = psycopg2.connect(dsn, options="-c client_encoding=UTF8")
        with conn:
            with conn.cursor() as cur:
                log.info("creando tablas QS/ASJC (si no existen)")
                cur.execute(DDL)

                log.info("cargando catalogos")
                cargar_catalogos(cur, filas, log)

                if args.skip_revista_asjc:
                    log.info("revista_asjc omitido (--skip-revista-asjc)")
                else:
                    log.info("poblando revista_asjc desde scopus_excelmar.asjc_codes")
                    llenar_revista_asjc(cur, log, args.reset_revista_asjc)

        log.info("OK")
        return 0
    except psycopg2.Error as err:
        log.error(f"error SQL: {err}")
        return 1
    finally:
        if conn is not None:
            conn.close()


if __name__ == "__main__":
    sys.exit(main())
