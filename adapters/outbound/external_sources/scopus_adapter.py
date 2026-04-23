import requests
import logging
import time
import os
import sys
from typing import List
from dotenv import load_dotenv
from domain.repositories.external_source_service import ExternalSourceService

load_dotenv(dotenv_path='.env')
logger = logging.getLogger(__name__)

BASE_SEARCH = "https://api.elsevier.com/content/search/scopus"
BASE_SERIAL = "https://api.elsevier.com/content/serial/title"


class ScopusAdapter(ExternalSourceService):

    def __init__(self):
        self.api_key = os.getenv("SCOPUS_API_KEY")
        self.headers = {
            "X-ELS-APIKey": self.api_key,
            "Accept": "application/json"
        }
        afiliaciones = os.getenv("SCOPUS_AFFILIATION_IDS", "")
        self.affiliation_ids = [a.strip() for a in afiliaciones.split(",") if a.strip()]

    def fetch_journals(self, query: str = None, limit: int = 5000) -> List[dict]:
        issns_vistos = set()
        revistas = []

        for af_id in self.affiliation_ids:
            logger.info(f"Buscando revistas para AF-ID: {af_id}")
            start = 0
            page_size = 25

            while True:
                params = {
                    "query": f"AF-ID({af_id})",
                    "field": "prism:issn,prism:eIssn,prism:publicationName,dc:publisher",
                    "count": page_size,
                    "start": start
                }

                res = None
                try:
                    res = requests.get(BASE_SEARCH, params=params, headers=self.headers, timeout=30)
                    res.raise_for_status()
                    data = res.json()

                    results = data.get("search-results", {}).get("entry", [])
                    if not results:
                        break

                    for work in results:
                        issn = work.get("prism:issn") or work.get("prism:eIssn")
                        if not issn or issn in issns_vistos:
                            continue
                        issns_vistos.add(issn)
                        revistas.append({
                            "issn": issn,
                            "eissn": work.get("prism:eIssn"),
                            "nombre": work.get("prism:publicationName"),
                            "editorial": work.get("dc:publisher"),
                            "fuente": "scopus"
                        })

                    total = int(data.get("search-results", {}).get("opensearch:totalResults", 0))
                    logger.info(f"AF-ID {af_id} - start {start} - {len(issns_vistos)} revistas de {total} trabajos")

                    if start + page_size >= total:
                        break

                    start += page_size
                    time.sleep(0.5)

                except Exception:
                    exc = sys.exc_info()[1]
                    logger.error(f"error en AF-ID {af_id} start {start}: {exc}")
                    break

        logger.info(f"Total revistas unicas encontradas: {len(revistas)}")
        return revistas

    def _get_metrics_entry(self, issn: str) -> dict:
        res = requests.get(
            BASE_SERIAL,
            headers=self.headers,
            params={"issn": issn, "view": "ENHANCED"},
            timeout=15
        )
        res.raise_for_status()
        if not res.text.strip():
            return {}
        data = res.json()
        entries = data.get("serial-metadata-response", {}).get("entry", [{}])
        return entries[0] if entries else {}

    def fetch_metrics(self, journal_id: str) -> dict:
        issn = journal_id
        resultado = {}

        for intento in range(3):
            time.sleep(0.5)
            entry = self._get_metrics_entry(issn)
            if not entry:
                time.sleep(2 ** intento)
                continue

            sjr_list = entry.get("SJRList", {}).get("SJR", [{}])
            sjr = sjr_list[0].get("$") if sjr_list else None
            sjr_anio = sjr_list[0].get("@year") if sjr_list else None

            snip_list = entry.get("SNIPList", {}).get("SNIP", [{}])
            snip = snip_list[0].get("$") if snip_list else None
            snip_anio = snip_list[0].get("@year") if snip_list else None

            cite_info = entry.get("citeScoreYearInfoList", {}) or {}
            cite_score = cite_info.get("citeScoreCurrentMetric")
            cite_score_anio = cite_info.get("citeScoreCurrentMetricYear")

            resultado = {
                "source_id": entry.get("source-id"),
                "issn": entry.get("prism:issn"),
                "eissn": entry.get("prism:eIssn"),
                "titulo": entry.get("dc:title"),
                "editorial": entry.get("dc:publisher"),
                "cobertura_inicio": entry.get("coverageStartYear"),
                "cobertura_fin": entry.get("coverageEndYear"),
                "open_access": entry.get("openaccessArticle"),
                "sjr": sjr,
                "sjr_anio": sjr_anio,
                "snip": snip,
                "snip_anio": snip_anio,
                "cite_score": cite_score,
                "cite_score_anio": cite_score_anio,
                "areas_tematicas": entry.get("subject-area"),
                "datos_anuales": entry.get("yearly-data", {}).get("info"),
                "raw_data": entry,
                "fuente": "scopus"
            }
            break

        return resultado