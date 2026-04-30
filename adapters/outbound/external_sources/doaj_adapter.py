import requests
import logging
import time
from typing import List
from domain.repositories.external_source_service import ExternalSourceService

logger = logging.getLogger(__name__)

BASE_URL = "https://doaj.org/api/search/journals/*"


class DoajAdapter(ExternalSourceService):

    def __init__(self):
        self.headers = {"User-Agent": "Metrik-Revistas/1.0 (mailto:biblioteca@unisimonbolivar.edu.co)"}

    def fetch_journals(self, query: str = None, limit: int = None) -> List[dict]:
        revistas = []
        page = 1
        page_size = 100

        while True:
            params = {
                "page": page,
                "pageSize": page_size
            }

            try:
                res = requests.get(BASE_URL, params=params, headers=self.headers, timeout=30)
                res.raise_for_status()
                data = res.json()
                results = data.get("results", [])

                if not results:
                    break

                revistas.extend(results)
                total = data.get("total", 0)
                logger.info(f"pagina {page} - extraidas {len(revistas)} de {total} revistas")

                if len(revistas) >= total:
                    break

                page += 1
                time.sleep(0.3)

            except requests.exceptions.RequestException as err:
                logger.error(f"error en pagina {page}: {err}")
                break

        return revistas

    def fetch_metrics(self, journal_id: str) -> dict:
        return {}

    def parsear_revista(self, row: dict) -> dict:
        bibjson = row.get("bibjson", {})

        licencias = bibjson.get("license", [])
        licencia = licencias[0].get("type") if licencias else None

        subjects = bibjson.get("subject", [])
        subjects_str = ", ".join([s.get("term", "") for s in subjects if s.get("term")])

        idiomas = bibjson.get("language", [])
        idiomas_str = ", ".join(idiomas) if idiomas else None

        keywords = bibjson.get("keywords", [])
        keywords_str = ", ".join(keywords) if keywords else None

        review_process = bibjson.get("editorial", {}).get("review_process", [])
        tipo_revision = ", ".join(review_process) if review_process else None

        apc = bibjson.get("apc", {})

        return {
            "doaj_id": row.get("id"),
            "eissn": bibjson.get("eissn"),
            "pissn": bibjson.get("pissn"),
            "titulo": bibjson.get("title"),
            "editorial": bibjson.get("publisher", {}).get("name"),
            "pais": bibjson.get("publisher", {}).get("country"),
            "idiomas": idiomas_str,
            "subjects": subjects_str,
            "licencia": licencia,
            "tiene_apc": apc.get("has_apc"),
            "apc_max": apc.get("max"),
            "apc_url": apc.get("url"),
            "anio_inicio_oa": bibjson.get("oa_start"),
            "tipo_revision": tipo_revision,
            "keywords": keywords_str,
            "created_date": row.get("created_date"),
            "last_updated": row.get("last_updated"),
        }