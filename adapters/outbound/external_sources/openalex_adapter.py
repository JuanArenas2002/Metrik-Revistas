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

                return res.json()

            except (requests.exceptions.RequestException, ValueError) as e:
                logger.warning(f"intento {intento + 1} fallido para {journal_id}: {e}")
                time.sleep(2 ** intento)

        return {}