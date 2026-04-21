import logging
import time
import re
import os
from typing import List
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from domain.repositories.external_source_service import ExternalSourceService

load_dotenv(dotenv_path='.env')
logger = logging.getLogger(__name__)

BASE_URL = "https://www.scimagojr.com/journalsearch.php"


class SCImagoAdapter(ExternalSourceService):

    def __init__(self):
        self.driver = None

    def _iniciar_driver(self):
        import undetected_chromedriver as uc
        options = uc.ChromeOptions()
        self.driver = uc.Chrome(options=options)

    def _cerrar_driver(self):
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None

    def _extraer_tabla(self, soup, clase):
        div = soup.find('div', class_=clase)
        if not div:
            return []
        tabla = div.find('table')
        if not tabla:
            return []
        datos = []
        for fila in tabla.find_all('tr')[1:]:
            celdas = fila.find_all('td')
            if len(celdas) >= 2:
                datos.append({
                    "anio": celdas[0].text.strip(),
                    "valor": celdas[1].text.strip()
                })
        return datos

    def _extraer_tabla_3col(self, soup, clase):
        div = soup.find('div', class_=clase)
        if not div:
            return []
        tabla = div.find('table')
        if not tabla:
            return []
        datos = []
        tipo_actual = None
        for fila in tabla.find_all('tr')[1:]:
            celdas = fila.find_all('td')
            if len(celdas) == 3:
                tipo_actual = celdas[0].text.strip()
                datos.append({
                    "tipo": tipo_actual,
                    "anio": celdas[1].text.strip(),
                    "valor": celdas[2].text.strip()
                })
            elif len(celdas) == 2:
                datos.append({
                    "tipo": tipo_actual,
                    "anio": celdas[0].text.strip(),
                    "valor": celdas[1].text.strip()
                })
        return datos

    def fetch_journals(self, query: str = None, limit: int = 100) -> List[dict]:
        return []

    def fetch_metrics(self, journal_id: str) -> dict:
        url = f"{BASE_URL}?q={journal_id}&tip=sid&clean=0"

        try:
            if not self.driver:
                self._iniciar_driver()

            self.driver.get(url)
            time.sleep(5)

            soup = BeautifulSoup(self.driver.page_source, 'html.parser')

            if "Un momento" in self.driver.title or "Just a moment" in self.driver.title:
                logger.warning(f"Cloudflare bloqueó la petición para {journal_id}")
                return {}

            # titulo
            titulo_tag = soup.find('h1')
            titulo = titulo_tag.text.strip() if titulo_tag else None

            # pais
            pais = None
            jsubtitle = soup.find('div', class_='jsubtitle')
            if jsubtitle:
                for a in jsubtitle.find_all('a'):
                    href = a.get('href', '')
                    if 'journalrank.php' in href and 'country=' in href:
                        pais = a.text.strip()
                        break

            # editorial, tipo_publicacion, issn_scimago, coverage
            editorial = None
            tipo_publicacion = None
            issn_scimago_raw = None
            coverage = None
            for cuadrado in soup.find_all('div', class_='cuadrado'):
                h2 = cuadrado.find('h2')
                if not h2:
                    continue
                label = h2.text.strip().lower()
                detalle = cuadrado.find('div', class_='cuadrado-detail')
                if not detalle:
                    continue
                valor = detalle.text.strip()
                if 'publisher' in label:
                    a = detalle.find('a')
                    editorial = a.text.strip() if a else valor
                elif 'publication type' in label:
                    tipo_publicacion = valor
                elif label == 'issn':
                    issn_scimago_raw = valor
                elif 'coverage' in label:
                    coverage = valor

            # separar issn en print y electronico
            # scimago muestra: "18763804, 20964803" (eissn primero, issn print segundo)
            issn_print = None
            eissn = None
            if issn_scimago_raw:
                partes = [p.strip() for p in issn_scimago_raw.split(',')]
                if len(partes) >= 2:
                    eissn = partes[0]
                    issn_print = partes[1]
                else:
                    eissn = partes[0]

            # SJR actual
            sjr = None
            sjr_tag = soup.find('span', class_='hsjr')
            if sjr_tag:
                sjr = sjr_tag.text.strip()

            # cuartil
            cuartil = None
            cuartil_div = soup.find('div', class_='hindexnumber hindex-white')
            if cuartil_div:
                match = re.search(r'Q\d', cuartil_div.text)
                cuartil = match.group() if match else None

            # anio del SJR actual
            sjr_anio = None
            sjr_anio_tag = soup.find('h2', class_='hindex-white')
            if sjr_anio_tag:
                match = re.search(r'\d{4}', sjr_anio_tag.text)
                sjr_anio = int(match.group()) if match else None

            # h-index
            h_index = None
            h_divs = soup.find_all('div', class_='hindexnumber')
            for d in h_divs:
                if 'hindex-white' not in d.get('class', []):
                    try:
                        h_index = int(d.text.strip())
                    except Exception:
                        pass
                    break

            # areas tematicas con categorias
            areas_tematicas = []
            for ul in soup.find_all('ul', class_='treecategory'):
                padre = ul.find_previous_sibling()
                area_nombre = padre.text.strip() if padre else None
                categorias = [li.text.strip() for li in ul.find_all('li')]
                if area_nombre:
                    areas_tematicas.append({
                        "area": area_nombre,
                        "categorias": categorias
                    })

            # SJR historico
            sjr_historico = []
            sjr_div = soup.find('div', class_='cell1x1 dynamiccell gsjr')
            if sjr_div:
                tabla = sjr_div.find('table')
                if tabla:
                    for fila in tabla.find_all('tr')[1:]:
                        celdas = fila.find_all('td')
                        if len(celdas) == 2:
                            sjr_historico.append({
                                "anio": celdas[0].text.strip(),
                                "sjr": celdas[1].text.strip()
                            })

            # total documentos historico
            total_documentos = self._extraer_tabla(soup, 'cell1x1 dynamiccell gtotldocs')

            # citas por documento historico
            citas_por_documento = self._extraer_tabla_3col(soup, 'cell1x2 dynamiccell')

            # apc historico
            apc_historico = self._extraer_tabla(soup, 'cell1x1 dynamiccell gestimatedapc')

            return {
                "source_id": journal_id,
                "titulo": titulo,
                "pais": pais,
                "editorial": editorial,
                "tipo_publicacion": tipo_publicacion,
                "issn_print": issn_print,
                "eissn": eissn,
                "coverage": coverage,
                "cuartil": cuartil,
                "sjr": float(sjr) if sjr else None,
                "sjr_anio": sjr_anio,
                "h_index": h_index,
                "areas_tematicas": areas_tematicas,
                "sjr_historico": sjr_historico,
                "total_documentos": total_documentos,
                "citas_por_documento": citas_por_documento,
                "apc_historico": apc_historico,
                "fuente": "scimago"
            }

        except Exception:
            import sys
            exc = sys.exc_info()[1]
            logger.error(f"error scraping {journal_id}: {exc}")
            return {}

    def fetch_metrics_by_issn(self, issn: str) -> dict:
        url = f"https://www.scimagojr.com/journalsearch.php?q={issn}&tip=issn&clean=0"

        try:
            if not self.driver:
                self._iniciar_driver()

            self.driver.get(url)
            time.sleep(4)

            soup = BeautifulSoup(self.driver.page_source, 'html.parser')

            if "Un momento" in self.driver.title or "Just a moment" in self.driver.title:
                logger.warning(f"Cloudflare bloqueó la petición para ISSN {issn}")
                return {}

            resultado_link = soup.find('a', class_='search_res_title')
            if not resultado_link:
                return {}

            href = resultado_link.get('href', '')
            match = re.search(r'q=(\d+)&tip=sid', href)
            if not match:
                return {}

            source_id = match.group(1)
            return self.fetch_metrics(source_id)

        except Exception:
            import sys
            exc = sys.exc_info()[1]
            logger.error(f"error scraping por ISSN {issn}: {exc}")
            return {}