import requests
import logging
import time
import os
from typing import List
from dotenv import load_dotenv
from domain.repositories.external_source_service import ExternalSourceService

load_dotenv()
logger = logging.getLogger(__name__)

USER_AGENT = "Metrik-Revistas/1.0 (mailto:biblioteca@unisimonbolivar.edu.co)"
BASE_WORKS = "https://api.openalex.org/works"
BASE_SOURCES = "https://api.openalex.org/sources"


class OpenAlexAdapter(ExternalSourceService):

    def __init__(self):
        self.headers = {"User-Agent": USER_AGENT}
        self.ror_id = os.getenv("ROR_ID")
        self.institution_id = os.getenv("OA_INSTITUTION_ID")

    def fetch_journals(self, query: str, limit: int = 100) -> List[dict]:
        # busca los trabajos de la universidad y extrae las revistas unicas
        issns_vistos = set()
        revistas = []
        page = 1

        while True:
            params = {
                
                "filter": f"institutions.ror:{query}",
                # alternativa con id de institucion openalex
                # "filter": f"authorships.institutions.id:{self.institution_id}",
                "per_page": 200,
                "page": page,
                "select": "id,primary_location"
            }

            try:
                res = requests.get(BASE_WORKS, params=params, headers=self.headers, timeout=30)
                res.raise_for_status()
                data = res.json()
                results = data.get("results", [])

                if not results:
                    break

                for work in results:
                    source = work.get("primary_location", {}).get("source")
                    if not source or source.get("type") != "journal":
                        continue
                    issn_l = source.get("issn_l")
                    # si no tiene issn_l usar el primer issn disponible
                    issn_key = issn_l or (source.get("issn") or [None])[0]
                    if not issn_key or issn_key in issns_vistos:
                        continue
                    issns_vistos.add(issn_key)
                    revistas.append(source)

                total = data.get("meta", {}).get("count", 0)
                logger.info(f"pagina {page} - {len(issns_vistos)} revistas de {total} trabajos")

                if page * 200 >= total:
                    break

                page += 1
                time.sleep(0.2)

            except requests.exceptions.RequestException as e:
                logger.error(f"error en pagina {page}: {e}")
                break

        return revistas

    def fetch_metrics(self, journal_id: str) -> dict:
        # obtiene los detalles completos de una revista
        source_id = journal_id.replace("https://openalex.org/", "")
        url = f"{BASE_SOURCES}/{source_id}"

        for intento in range(3):
            try:
                time.sleep(0.5)
                res = requests.get(url, headers=self.headers, timeout=15)
                res.raise_for_status()

                if not res.text.strip():
                    time.sleep(2 ** intento)
                    continue

                return res.json()

            except (requests.exceptions.RequestException, ValueError) as e:
                logger.warning(f"intento {intento + 1} fallido para {journal_id}: {e}")
                time.sleep(2 ** intento)

        return {}