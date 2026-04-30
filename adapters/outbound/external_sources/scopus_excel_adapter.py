import logging
import os
from typing import List
from openpyxl import load_workbook
from domain.repositories.external_source_service import ExternalSourceService

logger = logging.getLogger(__name__)

SCRIPTS_PATH = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'scripts'))


class ScopusExcelAdapter(ExternalSourceService):

    def __init__(self):
        self.scripts_path = SCRIPTS_PATH
        self.excel_path = os.path.join(self.scripts_path, 'scopus_Mar_2026.xlsx')

    def fetch_journals(self, query: str = None, limit: int = None) -> List[dict]:
        revistas = []
        try:
            wb = load_workbook(self.excel_path, read_only=True, data_only=True)
            ws = wb['Scopus Sources Mar. 2026']
            headers = [cell.value for cell in next(ws.iter_rows(min_row=1, max_row=1))]

            for row in ws.iter_rows(min_row=2, values_only=True):
                fila = dict(zip(headers, row))
                revistas.append(fila)

            wb.close()
            logger.info(f"Excel leido: {len(revistas)} revistas")
        except Exception as err:
            logger.error(f"error leyendo Excel de Scopus: {err}")

        return revistas

    def fetch_metrics(self, journal_id: str) -> dict:
        return {}

    def parsear_revista(self, row: dict) -> dict:
        def limpiar(val):
            if val is None:
                return None
            return str(val).strip() or None

        def es_si(val):
            if val is None:
               return False
            return str(val).strip().lower() in (
            'yes', 'y', 'true', '1',
            'discontinued by scopus',
            'medline',
            'articles in press',
            'unpaywall open access'
            )

        areas = []
        for col in ['Top level:\n\nLife Sciences', 'Top level:\n\nSocial Sciences',
                    'Top level:\n\nPhysical Sciences', 'Top level:\n\nHealth Sciences',
                    '1000 \nGeneral',
                    '1100\nAgricultural and Biological Sciences',
                    '1200\nArts and Humanities',
                    '1300\nBiochemistry, Genetics and Molecular Biology',
                    '1400\nBusiness, Management and Accounting',
                    '1500\nChemical Engineering',
                    '1600\nChemistry',
                    '1700\nComputer Science',
                    '1800\nDecision Sciences',
                    '1900\nEarth and Planetary Sciences',
                    '2000\nEconomics, Econometrics and Finance',
                    '2100\nEnergy',
                    '2200\nEngineering',
                    '2300\nEnvironmental Science',
                    '2400\nImmunology and Microbiology',
                    '2500\nMaterials Science',
                    '2600\nMathematics',
                    '2700\nMedicine',
                    '2800\nNeuroscience',
                    '2900\nNursing',
                    '3000\nPharmacology, Toxicology and Pharmaceutics',
                    '3100\nPhysics and Astronomy',
                    '3200\nPsychology',
                    '3300\nSocial Sciences',
                    '3400\nVeterinary',
                    '3500\nDentistry',
                    '3600\nHealth Professions']:
            val = row.get(col)
            if val:
                areas.append(str(val).strip())

        return {
            "source_id": limpiar(row.get('Sourcerecord ID')),
            "titulo": limpiar(row.get('Source Title')),
            "issn": limpiar(row.get('ISSN')),
            "eissn": limpiar(row.get('EISSN')),
            "activa": str(row.get('Active or Inactive') or '').strip().lower() == 'active',
            "coverage": limpiar(row.get('Coverage')),
            "descontinuada": es_si(row.get('Titles Discontinued by Scopus')),
            "idiomas": limpiar(row.get('Article Language in Source (Three-Letter ISO Language Codes)')),
            "medline": es_si(row.get('Medline-sourced Title? (See additional details under separate tab.)')),
            "open_access": limpiar(row.get('Open Access Status')),
            "articles_in_press": es_si(row.get('Articles in Press Included?')),
            "source_type": limpiar(row.get('Source Type')),
            "editorial": limpiar(row.get('Publisher')),
            "asjc_codes": limpiar(row.get('All Science Journal Classification Codes (ASJC)')),
            "areas_tematicas": areas,
        }