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
BASE_SOURCES = "https://api.openalex.org/sources"
BASE_WORKS = "https://api.openalex.org/works"


def _parsear_ods(grupos: list) -> list:
    """group_by de OpenAlex -> [{id, nombre, trabajos}] ordenado, sin conteos en 0."""
    return [
        {"id": int(g["key"].rsplit("/", 1)[1]), "nombre": g["key_display_name"], "trabajos": g["count"]}
        for g in grupos if g.get("count")
    ]


class OpenAlexAdapter(ExternalSourceService):

    def __init__(self):
        self.api_key = os.getenv("OPENALEX_API_KEY")
        self.headers = {"User-Agent": "Metrik-Revistas/1.0 (mailto:biblioteca@unisimonbolivar.edu.co)"}

    def fetch_journals(self, query: str = None, limit: int = None) -> List[dict]:
        revistas = []
        cursor = "*"

        while True:
            params = {
                    "filter": "type:journal",
                    "per_page": 200,
                    "cursor": cursor,
                    "select": "id,issn_l,issn,display_name,type"
}

            if self.api_key:
                params["api_key"] = self.api_key

            try:
                res = requests.get(BASE_SOURCES, params=params, headers=self.headers, timeout=30)
                res.raise_for_status()
                data = res.json()
                results = data.get("results", [])

                if not results:
                    break

                revistas.extend(results)
                logger.info(f"extraidas {len(revistas)} revistas")

                cursor = data.get("meta", {}).get("next_cursor")
                if not cursor:
                    break

                time.sleep(0.2)

            except requests.exceptions.RequestException as e:
                logger.error(f"error extrayendo revistas: {e}")
                break

        return revistas

    def fetch_metrics(self, journal_id: str) -> dict:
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

                data = res.json()
                # El source de OpenAlex no trae ODS; se derivan agregando sus works por SDG
                data["sustainable_development_goals"] = self._fetch_ods(source_id)
                return data

            except (requests.exceptions.RequestException, ValueError) as e:
                logger.warning(f"intento {intento + 1} fallido para {journal_id}: {e}")
                time.sleep(2 ** intento)

        return {}

    def _fetch_ods(self, source_id: str) -> list:
        """ODS de la revista = distribucion de sus works por SDG (works group_by)."""
        params = {
            "filter": f"primary_location.source.id:{source_id}",
            "group_by": "sustainable_development_goals.id",
        }
        if self.api_key:
            params["api_key"] = self.api_key
        try:
            res = requests.get(BASE_WORKS, params=params, headers=self.headers, timeout=30)
            res.raise_for_status()
            return _parsear_ods(res.json().get("group_by", []))
        except (requests.exceptions.RequestException, ValueError) as e:
            logger.warning(f"ODS fallido para {source_id}: {e}")
            return []