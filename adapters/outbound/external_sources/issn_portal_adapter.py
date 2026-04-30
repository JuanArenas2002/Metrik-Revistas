import logging
import requests
from bs4 import BeautifulSoup
from typing import List
from domain.repositories.external_source_service import ExternalSourceService

logger = logging.getLogger(__name__)

BASE_URL = "https://portal.issn.org/resource/ISSN/{issn}"
ENCABEZADOS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}


class ISSNPortalAdapter(ExternalSourceService):

    def fetch_journals(self, query: str = None, limit: int = None) -> List[dict]:
        return []

    def fetch_metrics(self, issn: str) -> dict:
        issn_formato = self._normalizar_issn(issn)
        try:
            url = BASE_URL.format(issn=issn_formato)
            respuesta = requests.get(url, headers=ENCABEZADOS, timeout=15)

            if respuesta.status_code == 404:
                logger.info(f"ISSN {issn_formato} no encontrado en portal ISSN")
                return {}

            respuesta.raise_for_status()
            soup = BeautifulSoup(respuesta.text, "html.parser")

            return self._parsear(soup, issn_formato)

        except Exception as err:
            logger.error(f"error scraping portal ISSN {issn_formato}: {err}")
            return {}

    def _normalizar_issn(self, issn: str) -> str:
        issn = str(issn).replace("-", "").strip().zfill(8)
        return f"{issn[:4]}-{issn[4:]}"

    def _parsear(self, soup: BeautifulSoup, issn_busqueda: str) -> dict:
        datos = {"issn_busqueda": issn_busqueda}

        def obtener_campo(seccion, data_key):
            if not seccion:
                return None
            dd = seccion.find("dd", {"data-key": data_key})
            return dd.get_text(strip=True) if dd else None

        def obtener_todos(seccion, data_key):
            if not seccion:
                return []
            return [dd.get_text(strip=True) for dd in seccion.find_all("dd", {"data-key": data_key})]

         # identifiers
        sec_id = soup.find("section", id="record-identifiers")
        datos["issn"] = obtener_campo(sec_id, "issn")
        dd_issnl = sec_id.find("dd", {"data-issnl": True}) if sec_id else None
        datos["issn_l"] = dd_issnl.get_text(strip=True) if dd_issnl else None

        # titulo
        sec_titles = soup.find("section", id="record-titles")
        datos["titulo"] = obtener_campo(sec_titles, "title-proper")

        # publicacion
        sec_publicacion = soup.find("section", id="record-publication")
        if sec_publicacion:
            datos["tipo"] = obtener_campo(sec_publicacion, "medium")
            datos["frecuencia"] = obtener_campo(sec_publicacion, "frequency")
            datos["pais"] = obtener_campo(sec_publicacion, "country")
            datos["idioma"] = obtener_campo(sec_publicacion, "language")

            for dl in sec_publicacion.find_all("dl", class_="record__field"):
                dt = dl.find("dt")
                dd = dl.find("dd")
                if dt and dd:
                    label = dt.get_text(strip=True)
                    valor = dd.get_text(strip=True)
                    if "Dates of publication" in label:
                        datos["fechas_publicacion"] = valor
                    elif label == "Status:":
                        datos["estado"] = valor
                    elif label == "Type:":
                        if not datos.get("tipo"):
                            datos["tipo"] = valor

        # subjects
        sec_sub = soup.find("section", id="record-subjects")
        if sec_sub:
            datos["subjects"] = sec_sub.get_text(" ", strip=True).replace("Subjects", "").replace("Subject added entries:", "").strip()

        # covered by
        sec_cov = soup.find("section", id="record-covered-by")
        if sec_cov:
            fuentes = []
            for enlace in sec_cov.find_all("a", class_="link--external"):
                fuentes.append({
                    "nombre": enlace.get_text(strip=True),
                    "url": enlace.get("href", "")
                })
            datos["covered_by"] = fuentes

        # archival status
        sec_archivo = soup.find("section", id="record-archival")
        if sec_archivo:
            datos["archival_status"] = sec_archivo.get_text(" ", strip=True).replace("Archival status", "").strip()

        # record
        sec_rec = soup.find("section", id="record-record")
        if sec_rec:
            texto = sec_rec.get_text(" ", strip=True)
            if "Created:" in texto:
                datos["fecha_creacion"] = texto.split("Created:")[-1].split("By:")[0].strip()
            if "Last modified:" in texto:
                datos["fecha_modificacion"] = texto.split("Last modified:")[-1].split("ISSN Center")[0].strip()
            if "ISSN Center responsible for the record:" in texto:
                datos["centro_responsable"] = texto.split("ISSN Center responsible for the record:")[-1].strip()

        return datos