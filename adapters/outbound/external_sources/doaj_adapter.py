import io
import logging
import csv
from typing import List
from domain.repositories.external_source_service import ExternalSourceService

logger = logging.getLogger(__name__)


class DoajAdapter(ExternalSourceService):

    def __init__(self):
        self._content: bytes = None

    def fetch_journals(self, query: str = None, limit: int = None) -> List[dict]:
        revistas = []
        try:
            text = self._content.decode('utf-8-sig')
            reader = csv.DictReader(io.StringIO(text))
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