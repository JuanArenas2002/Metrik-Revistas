import logging
import os
from typing import List
from openpyxl import load_workbook
from domain.repositories.external_source_service import ExternalSourceService

logger = logging.getLogger(__name__)

SCRIPTS_PATH = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'scripts'))

_INDICES_CONOCIDOS = sorted([
    "ERIH PLUS (European Reference Index for the Humanities and Social Sciences)",
    "Iresie (Indice de Revistas de Educación Superior e Investigación Educativa)",
    "LILACS (Literatura Latino-Americana e do Caribe em Ciências da Saúde)",
    "Clase (Citas Latinoamericanas en Ciencias Sociales y Humanidades)",
    "ASFA (Aquatic Sciences and Fisheries Abstracts)",
    "Clasificación Integrada de Revistas Científicas (CIRC)",
    "BIBLIBLAT. Bibliografía Latinoamericana",
    "Latin American Journals Online (LAMJOL)",
    "Directory of Open Access Journals (DOAJ)",
    "Emerging Sources Citation Index (ESCI)",
    "HLAS (Handbook of Latin American Studies)",
    "Núcleo Básico de Revistas Argentinas",
    "Science Citation Index Expanded",
    "Social Sciences Citation Index",
    "Arts & Humanities Citation Index",
    "Current Contents: Life Sciences",
    "Latindex-Catálogo",
    "Latindex-Directorio",
    "Biological Abstracts",
    "Philosopher's Index",
    "Zoological Record",
    "Excerpta Medica",
    "Biosis Previews",
    "Informe Académico",
    "Google Scholar",
    "InDICEs-CSIC",
    "PsycINFO",
    "PSICODOC",
    "DIALNET",
    "Redalyc",
    "Medline",
    "SciELO",
    "Scopus",
    "Ulrich's",
    "EMBASE",
    "ROAD",
    "MIAR",
    "Carhus Plus",
    "Clasificación Integrada de Revistas Científicas (CIRC)",
    "Directory of Open Access Journals (DOAJ)",
    "EBSCO Education Source",
    "ERIH PLUS (European Reference Index for the Humanities and Social Sciences)",
    "Google Scholar",
    "Latindex-Directorio",
    "Publindex (Indice de publicaciones seriadas científicas y tecnológicas colombianas)",
    "Redalyc",
    "SciELO",
    "MIAR Mir@bel",
], key=len, reverse=True)


def parsear_indizaciones(val: str):
    if not val:
        return None
    texto = str(val).strip()
    encontrados = []
    for nombre in _INDICES_CONOCIDOS:
        if nombre in texto:
            encontrados.append(nombre)
            texto = texto.replace(nombre, "")
    resto = texto.strip()
    if resto:
        encontrados.append(resto)
    return encontrados if encontrados else None


class LatindexExcelAdapter(ExternalSourceService):

    def __init__(self):
        self.excel_path = os.path.join(SCRIPTS_PATH, 'latindex_completo.xlsx')

    def fetch_journals(self, query: str = None, limit: int = None) -> List[dict]:
        revistas = []
        try:
            wb = load_workbook(self.excel_path, read_only=True, data_only=True)
            ws = wb.active
            headers = [cell.value for cell in next(ws.iter_rows(min_row=1, max_row=1))]

            for row in ws.iter_rows(min_row=2, values_only=True):
                fila = dict(zip(headers, row))
                revistas.append(fila)

            wb.close()
            logger.info(f"Excel Latindex leido: {len(revistas)} revistas")
        except Exception as err:
            logger.error(f"error leyendo Excel de Latindex: {err}")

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
            return str(val).strip().lower() in ('sí', 'si', 'yes', 'y', 'true', '1')

        def entero(val):
            try:
                v = int(str(val).strip())
                return None if v == 9999 else v
            except:
                return None

        return {
            "issn_busqueda": limpiar(row.get('ISSN:')),
            "folio": limpiar(row.get('Folio:')),
            "titulo": limpiar(row.get('Título clave:')),
            "titulo_abreviado": limpiar(row.get('Título abreviado:')),
            "pais": limpiar(row.get('País:')),
            "pais_revista": limpiar(row.get('País de la revista:')),
            "situacion": limpiar(row.get('Situación:')),
            "anio_inicio": entero(row.get('Año de inicio:')),
            "anio_termino": entero(row.get('Año de término:')),
            "frecuencia": limpiar(row.get('Frecuencia:')),
            "otros_titulos": limpiar(row.get('Otros títulos:')),
            "issn": limpiar(row.get('ISSN:')),
            "idioma": limpiar(row.get('Idioma:')),
            "tema": limpiar(row.get('Tema:')),
            "subtema": limpiar(row.get('Subtema:')),
            "organismo_responsable": limpiar(row.get('Organismo responsable:')),
            "editorial": limpiar(row.get('Editorial:')),
            "ciudad": limpiar(row.get('Ciudad:')),
            "estado_provincia": limpiar(row.get('Estado/Provincia/Departamento:')),
            "correo": limpiar(row.get('Correo:')),
            "datos_contacto": limpiar(row.get('Datos de contacto:')),
            "naturaleza_publicacion": limpiar(row.get('Naturaleza de la publicación:')),
            "naturaleza_organismo": limpiar(row.get('Naturaleza del organismo responsable:')),
            "indizaciones": parsear_indizaciones(row.get('Indizaciones:')),
            "derechos_uso": limpiar(row.get('Derechos de uso:')),
            "cargos": limpiar(row.get('Cargos:')),
            "arbitrada": es_si(row.get('Revista arbitrada:')),
            "acceso_abierto": es_si(row.get('Revista de acceso abierto:')),
            "centro_acopio": limpiar(row.get('Centro de acopio:')),
            "fecha_ingreso": limpiar(row.get('Fecha de ingreso:')),
            "fecha_modificacion": limpiar(row.get('Fecha de última modificación:')),
            "notas": limpiar(row.get('Notas:')),
            "titulo_anterior": limpiar(row.get('Título anterior:')),
            "titulo_posterior": limpiar(row.get('Título posterior:')),
        }