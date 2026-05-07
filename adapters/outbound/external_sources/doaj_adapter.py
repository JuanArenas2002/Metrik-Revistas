import logging
import csv
import os
from typing import List
from domain.repositories.external_source_service import ExternalSourceService

logger = logging.getLogger(__name__)

SCRIPTS_PATH = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'scripts'))


class DoajAdapter(ExternalSourceService):

    def __init__(self):
        self.csv_path = os.path.join(SCRIPTS_PATH, 'doaj_03_04_2026.csv')

    def fetch_journals(self, query: str = None, limit: int = None) -> List[dict]:
        revistas = []
        try:
            with open(self.csv_path, encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                revistas = [row for row in reader]
            logger.info(f"CSV leido: {len(revistas)} revistas")
        except Exception as err:
            logger.error(f"error leyendo CSV de DOAJ: {err}")
        return revistas

    def fetch_metrics(self, journal_id: str) -> dict:
        return {}

    def parsear_revista(self, row: dict) -> dict:
        def limpiar(val):
            if val is None:
                return None
            return str(val).strip() or None

        return {
            "doaj_id": limpiar(row.get("URL in DOAJ", "")).split("/")[-1] if row.get("URL in DOAJ") else None,
            "eissn": limpiar(row.get("Journal EISSN (online version)")),
            "pissn": limpiar(row.get("Journal ISSN (print version)")),
            "titulo": limpiar(row.get("Journal title")),
            "editorial": limpiar(row.get("Publisher")),
            "pais": limpiar(row.get("Country of publisher")),
            "idiomas": limpiar(row.get("Languages in which the journal accepts manuscripts")),
            "subjects": limpiar(row.get("Subjects")),
            "licencia": limpiar(row.get("Journal license")),
            "tiene_apc": limpiar(row.get("APC", "")).lower() == "yes" if row.get("APC") else None,
            "apc_max": limpiar(row.get("APC amount")),
            "apc_url": limpiar(row.get("APC information URL")),
            "anio_inicio_oa": limpiar(row.get("When did the journal start to publish all content using an open license?")),
            "tipo_revision": limpiar(row.get("Review process")),
            "keywords": limpiar(row.get("Keywords")),
            "created_date": limpiar(row.get("Added on Date")),
            "last_updated": limpiar(row.get("Last updated Date")),
        }