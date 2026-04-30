import logging
import time
import random
import requests
from bs4 import BeautifulSoup
from typing import List
from domain.repositories.external_source_service import ExternalSourceService

logger = logging.getLogger(__name__)

BASE_BUSQUEDA = "https://www.latindex.org/latindex/Solr/Busqueda"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}


class LatindexAdapter(ExternalSourceService):

    def fetch_journals(self, query: str = None, limit: int = None) -> List[dict]:
        return []

    def fetch_metrics(self, issn: str) -> dict:
        issn_formato = self._normalizar_issn(issn)

        try:
            params = {"idModBus": "0", "buscar": issn_formato}
            response = requests.get(BASE_BUSQUEDA, params=params, headers=HEADERS, timeout=15)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")

            div_resultado = soup.find("div", class_="found-item")
            if not div_resultado:
                logger.info(f"ISSN {issn_formato} no encontrado en Latindex")
                return {}

            link = div_resultado.find("a", class_="notranslate")
            if not link:
                return {}

            url_ficha = link["href"]
            time.sleep(random.uniform(1, 3))

            response = requests.get(url_ficha, headers=HEADERS, timeout=15)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")

            registro = soup.find("div", id="datos-reg-completo")
            if not registro:
                return {}

            datos = {"issn_busqueda": issn_formato}
            for tabla in registro.find_all("table"):
                for fila in tabla.find_all("tr"):
                    campo = fila.find("th")
                    valor = fila.find("td")
                    if campo and valor:
                        datos[campo.get_text(strip=True)] = valor.get_text(" ", strip=True)

            return self._parsear_ficha(datos, issn_formato)

        except Exception as err:
            logger.error(f"error scraping Latindex ISSN {issn_formato}: {err}")
            return {}

    def _normalizar_issn(self, issn: str) -> str:
        issn = str(issn).replace("-", "").strip().zfill(8)
        return f"{issn[:4]}-{issn[4:]}"

    def _parsear_ficha(self, datos: dict, issn_busqueda: str) -> dict:
        def es_si(val):
            return str(val).strip().lower() == "sí" if val else False

        def entero(val):
            try:
                v = int(str(val).strip())
                return None if v == 9999 else v
            except:
                return None

        def limpiar(val):
            if not val:
                return None
            return str(val).replace("¡Copiado!", "").strip() or None

        return {
            "issn_busqueda": issn_busqueda,
            "folio": datos.get("Folio:"),
            "titulo": datos.get("Título clave:"),
            "pais": datos.get("País:"),
            "situacion": datos.get("Situación:"),
            "anio_inicio": entero(datos.get("Año de inicio:")),
            "anio_termino": entero(datos.get("Año de término:")),
            "frecuencia": datos.get("Frecuencia:"),
            "otros_titulos": datos.get("Otros títulos:"),
            "issn": datos.get("ISSN:"),
            "idioma": datos.get("Idioma:"),
            "tema": datos.get("Tema:"),
            "subtema": datos.get("Subtema:"),
            "organismo_responsable": datos.get("Organismo responsable:"),
            "editorial": datos.get("Editorial:"),
            "ciudad": datos.get("Ciudad:"),
            "estado_provincia": datos.get("Estado/Provincia/Departamento:"),
            "correo": limpiar(datos.get("Correo:")),
            "datos_contacto": datos.get("Datos de contacto:"),
            "naturaleza_publicacion": datos.get("Naturaleza de la publicación:"),
            "naturaleza_organismo": datos.get("Naturaleza del organismo responsable:"),
            "indizaciones": datos.get("Indizaciones:"),
            "derechos_uso": datos.get("Derechos de uso:"),
            "cargos": datos.get("Cargos:"),
            "arbitrada": es_si(datos.get("Revista arbitrada:")),
            "acceso_abierto": es_si(datos.get("Revista de acceso abierto:")),
            "centro_acopio": datos.get("Centro de acopio:"),
            "fecha_ingreso": datos.get("Fecha de ingreso:"),
            "fecha_modificacion": datos.get("Fecha de última modificación:"),
        }