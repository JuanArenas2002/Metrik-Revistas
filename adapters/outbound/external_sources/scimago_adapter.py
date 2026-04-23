import logging
import csv
import os
import re
from typing import List
from dotenv import load_dotenv
from domain.repositories.external_source_service import ExternalSourceService

load_dotenv(dotenv_path='.env')
logger = logging.getLogger(__name__)

SCRIPTS_PATH = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'scripts'))


class SCImagoAdapter(ExternalSourceService):

    def __init__(self):
        self.scripts_path = SCRIPTS_PATH

    def _get_csv_path(self, anio: int) -> str:
        return os.path.join(self.scripts_path, f'scimagojr_{anio}.csv')

    def fetch_journals(self, anio: int = 2025) -> List[dict]:
        # lee el csv de scimago del año indicado y devuelve todas las revistas
        revistas = []
        csv_path = self._get_csv_path(anio)

        for encoding in ('utf-8', 'latin-1'):
            try:
                with open(csv_path, encoding=encoding, newline='') as f:
                    reader = csv.DictReader(f, delimiter=';')
                    for row in reader:
                        revistas.append(row)
                logger.info(f"CSV {anio} leido: {len(revistas)} revistas")
                break
            except UnicodeDecodeError:
                revistas = []
                continue
            except Exception as err:
                logger.error(f"error leyendo CSV {anio} de SCImago: {err}")
                break

        return revistas

    def fetch_metrics(self, journal_id: str) -> dict:
        return {}

    def fetch_metrics_by_issn(self, issn: str) -> dict:
        return {}

    def parsear_revista(self, row: dict, anio: int) -> dict:
        # separar ISSNs
        issn_raw = row.get('Issn', '').strip()
        issn_print = None
        eissn = None
        if issn_raw:
            partes = [p.strip() for p in issn_raw.split(',')]
            if len(partes) >= 2:
                eissn = partes[0]
                issn_print = partes[1]
            else:
                issn_print = partes[0]

        # open access
        oa_raw = row.get('Open Access', '').strip().lower()
        open_access = oa_raw == 'yes'

        # SJR
        sjr_raw = row.get('SJR', '').strip().replace(',', '.')
        sjr = None
        try:
            sjr = float(sjr_raw) if sjr_raw else None
        except ValueError:
            pass

        # cuartil
        cuartil = row.get('SJR Best Quartile', '').strip() or None

        # h_index
        h_index = None
        try:
            h_raw = row.get('H index', '').strip()
            h_index = int(h_raw) if h_raw else None
        except ValueError:
            pass

        # total docs del año
        total_docs = None
        try:
            td_raw = row.get(f'Total Docs. ({anio})', '').strip()
            total_docs = int(td_raw) if td_raw else None
        except ValueError:
            pass

        # total docs 3 years
        total_docs_3years = None
        try:
            td3_raw = row.get('Total Docs. (3years)', '').strip()
            total_docs_3years = int(td3_raw) if td3_raw else None
        except ValueError:
            pass

        # total citas 3 years
        total_citas_3years = None
        try:
            tc_raw = row.get('Total Citations (3years)', '').strip()
            total_citas_3years = int(tc_raw) if tc_raw else None
        except ValueError:
            pass

        # citas por doc
        citas_por_doc_raw = row.get('Citations / Doc. (2years)', '').strip().replace(',', '.')
        citas_por_doc = None
        try:
            citas_por_doc = float(citas_por_doc_raw) if citas_por_doc_raw else None
        except ValueError:
            pass

        # areas tematicas
        areas_raw = row.get('Areas', '').strip()
        areas_tematicas = [a.strip() for a in areas_raw.split(';') if a.strip()] if areas_raw else []

        # categorias con cuartil
        categorias_raw = row.get('Categories', '').strip()
        categorias = []
        if categorias_raw:
            for cat in categorias_raw.split(';'):
                cat = cat.strip()
                if cat:
                    match = re.search(r'^(.*?)\s*\((Q\d)\)$', cat)
                    if match:
                        categorias.append({
                            "categoria": match.group(1).strip(),
                            "cuartil": match.group(2)
                        })
                    else:
                        categorias.append({"categoria": cat, "cuartil": None})

        return {
            "source_id": row.get('Sourceid', '').strip(),
            "titulo": row.get('Title', '').strip(),
            "tipo": row.get('Type', '').strip(),
            "issn_print": issn_print,
            "eissn": eissn,
            "editorial": row.get('Publisher', '').strip(),
            "pais": row.get('Country', '').strip(),
            "region": row.get('Region', '').strip(),
            "open_access": open_access,
            "coverage": row.get('Coverage', '').strip(),
            "areas_tematicas": areas_tematicas,
            "anio": anio,
            "cuartil": cuartil,
            "sjr": sjr,
            "h_index": h_index,
            "total_docs": total_docs,
            "total_docs_3years": total_docs_3years,
            "total_citas_3years": total_citas_3years,
            "citas_por_doc": citas_por_doc,
            "categorias": categorias,
        }