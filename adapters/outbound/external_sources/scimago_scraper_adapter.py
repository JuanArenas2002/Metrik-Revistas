import logging
import time
import random
import re
import requests
from bs4 import BeautifulSoup
from typing import List, Optional

logger = logging.getLogger(__name__)

BASE_URL = "https://www.scimagojr.com"
SEARCH_URL = f"{BASE_URL}/journalsearch.php"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9,es;q=0.8",
    "Accept-Encoding": "gzip, deflate",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Cache-Control": "max-age=0",
}


class SCImagoScraperAdapter:

    def __init__(self, delay_min: float = 3.0, delay_max: float = 6.0):
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self.delay_min = delay_min
        self.delay_max = delay_max
        self._session_iniciada = False

    def _sleep(self):
        time.sleep(random.uniform(self.delay_min, self.delay_max))

    def _iniciar_sesion(self):
        """Visita la home para obtener cookies antes de hacer búsquedas."""
        if self._session_iniciada:
            return
        try:
            resp = self.session.get(BASE_URL, timeout=20)
            resp.raise_for_status()
            self._session_iniciada = True
            logger.info("Sesión SCImago iniciada (cookies obtenidas)")
            time.sleep(random.uniform(2.0, 4.0))
        except Exception as err:
            logger.warning(f"No se pudo iniciar sesión en SCImago: {err}")

    def _get(self, url: str, params: dict = None, referer: str = None) -> Optional[BeautifulSoup]:
        try:
            headers_extra = {}
            if referer:
                headers_extra["Referer"] = referer
            resp = self.session.get(url, params=params, headers=headers_extra, timeout=20)
            resp.raise_for_status()
            return BeautifulSoup(resp.text, "html.parser")
        except Exception as err:
            logger.error(f"Error GET {url} params={params}: {err}")
            return None

    def _normalizar_issn(self, issn: str) -> Optional[str]:
        if not issn:
            return None
        clean = re.sub(r'[^0-9Xx]', '', str(issn))
        clean = clean.upper()
        if len(clean) == 8:
            return f"{clean[:4]}-{clean[4:]}"
        # already has dash or unrecognized format
        if re.match(r'^\d{4}-[\dX]{4}$', str(issn).strip().upper()):
            return str(issn).strip().upper()
        return issn.strip() or None

    def buscar_source_id(self, issn: str) -> Optional[str]:
        issn_fmt = self._normalizar_issn(issn)
        if not issn_fmt:
            logger.warning(f"ISSN inválido: {issn}")
            return None
        logger.info(f"Buscando source_id para ISSN {issn_fmt}")

        self._iniciar_sesion()

        soup = self._get(
            SEARCH_URL,
            params={"q": issn_fmt, "tip": "issn", "clean": "0"},
            referer=BASE_URL,
        )
        if not soup:
            return None

        # Links de resultados tienen formato: /journalsearch.php?q=SOURCEID&tip=sid
        for a in soup.find_all("a", href=True):
            href = a["href"]
            match = re.search(r'[?&]q=(\d+)', href)
            if match and "tip=sid" in href:
                return match.group(1)

        # Alternativa: atributos data-journalid en elementos interactivos
        for el in soup.find_all(attrs={"data-journalid": True}):
            return str(el["data-journalid"])

        logger.warning(f"No se encontró source_id para ISSN {issn_fmt}")
        return None

    def scrapear_journal(self, source_id: str) -> Optional[dict]:
        soup = self._get(
            SEARCH_URL,
            params={"q": source_id, "tip": "sid"},
            referer=SEARCH_URL,
        )
        if not soup:
            return None

        datos = {
            "source_id": source_id,
            "titulo": None,
            "tipo": None,
            "issn_print": None,
            "eissn": None,
            "editorial": None,
            "pais": None,
            "region": None,
            "open_access": False,
            "coverage": None,
            "areas_tematicas": [],
        }

        # Título en <h1>
        h1 = soup.find("h1")
        if h1:
            datos["titulo"] = h1.get_text(strip=True)

        # Datos estáticos: la página usa <h2> como label y el siguiente sibling como valor
        info_text = {}
        info_sib = {}
        for h2 in soup.find_all("h2"):
            key = h2.get_text(strip=True)
            sib = h2.find_next_sibling()
            if sib and key:
                info_text[key] = " ".join(sib.get_text(strip=True).split())
                info_sib[key] = sib

        datos["tipo"] = info_text.get("Publication type")
        datos["editorial"] = info_text.get("Publisher")
        datos["pais"] = info_text.get("Country")
        datos["coverage"] = info_text.get("Coverage")

        # ISSN: puede ser uno solo ("09658564") o dos separados por coma ("08643466, 15613127")
        # Misma convención que el CSV adapter: si hay dos → primero=eissn, segundo=issn_print
        issn_raw = info_text.get("ISSN", "")
        partes_issn = [p.strip() for p in issn_raw.split(",") if p.strip()]
        if len(partes_issn) >= 2:
            datos["eissn"] = self._normalizar_issn(partes_issn[0])
            datos["issn_print"] = self._normalizar_issn(partes_issn[1])
        elif len(partes_issn) == 1:
            datos["issn_print"] = self._normalizar_issn(partes_issn[0])
            datos["eissn"] = None

        # Open Access: busca icono/badge OA en la página
        oa_el = soup.find(class_=re.compile(r'\boa\b|open.?access', re.I))
        datos["open_access"] = oa_el is not None

        # Áreas temáticas: solo los nombres de área broad (con area= en href)
        sa_sib = info_sib.get("Subject Area and Category")
        if sa_sib:
            datos["areas_tematicas"] = [
                a.get_text(strip=True)
                for a in sa_sib.find_all("a", href=True)
                if "area=" in a["href"]
            ]

        # H-Index global (mismo valor para todos los años, igual que en los CSVs)
        h_index_global = None
        h_str = info_text.get("H-Index", "").strip()
        if h_str.isdigit():
            h_index_global = int(h_str)

        metricas = self._extraer_metricas_multitabla(soup)
        if h_index_global is not None:
            for m in metricas:
                m["h_index"] = h_index_global
        datos["metricas"] = metricas

        return datos

    def _extraer_metricas_multitabla(self, soup: BeautifulSoup) -> List[dict]:
        """Fusiona datos de múltiples tablas separadas por tipo de métrica."""
        sjr_x_anio: dict = {}
        docs_x_anio: dict = {}
        citas_doc_x_anio: dict = {}
        total_citas_x_anio: dict = {}
        quartil_x_anio: dict = {}
        cats_x_anio: dict = {}

        for table in soup.find_all("table"):
            headers = [th.get_text(strip=True) for th in table.find_all("th")]

            tbody = table.find("tbody")
            rows = tbody.find_all("tr") if tbody else table.find_all("tr")[1:]

            def celdas(row):
                return [td.get_text(strip=True) for td in row.find_all("td")]

            # Year | SJR
            if headers == ["Year", "SJR"]:
                for r in rows:
                    c = celdas(r)
                    if len(c) == 2 and c[0].isdigit():
                        try:
                            sjr_x_anio[int(c[0])] = float(c[1].replace(",", "."))
                        except ValueError:
                            pass

            # Year | Documents  (total docs anuales)
            elif headers == ["Year", "Documents"]:
                for r in rows:
                    c = celdas(r)
                    if len(c) == 2 and c[0].isdigit():
                        try:
                            docs_x_anio[int(c[0])] = int(c[1])
                        except ValueError:
                            pass

            # Cites per document | Year | Value
            elif headers == ["Cites per document", "Year", "Value"]:
                for r in rows:
                    c = celdas(r)
                    if len(c) == 3 and c[0] == "Cites / Doc. (2 years)" and c[1].isdigit():
                        try:
                            citas_doc_x_anio[int(c[1])] = float(c[2].replace(",", "."))
                        except ValueError:
                            pass

            # Cites | Year | Value  (Total Cites por año)
            elif headers == ["Cites", "Year", "Value"]:
                for r in rows:
                    c = celdas(r)
                    if len(c) == 3 and c[0] == "Total Cites" and c[1].isdigit():
                        try:
                            total_citas_x_anio[int(c[1])] = int(re.sub(r'[^\d]', '', c[2]))
                        except ValueError:
                            pass

            # Category | Year | Quartile
            elif headers == ["Category", "Year", "Quartile"]:
                for r in rows:
                    c = celdas(r)
                    if len(c) == 3 and c[1].isdigit():
                        anio = int(c[1])
                        cat, q = c[0], c[2]
                        q_valido = q if re.match(r'^Q[1-4]$', q) else None

                        cats_x_anio.setdefault(anio, []).append(
                            {"categoria": cat, "cuartil": q_valido}
                        )
                        # Mejor cuartil = número más bajo
                        if q_valido:
                            actual = quartil_x_anio.get(anio)
                            if not actual or int(q[1]) < int(actual[1]):
                                quartil_x_anio[anio] = q_valido

        all_years = sorted(set(sjr_x_anio) | set(docs_x_anio))

        # total_docs_3years: suma rodante de docs en los 3 años previos (inclusive año actual)
        docs_3years_x_anio = {}
        for anio in all_years:
            ventana = [docs_x_anio[y] for y in (anio - 2, anio - 1, anio) if y in docs_x_anio]
            docs_3years_x_anio[anio] = sum(ventana) if ventana else None

        return [
            {
                "anio": anio,
                "sjr": sjr_x_anio.get(anio),
                "cuartil": quartil_x_anio.get(anio),
                "h_index": None,
                "total_docs": docs_x_anio.get(anio),
                "total_docs_3years": docs_3years_x_anio.get(anio),
                "total_citas_3years": total_citas_x_anio.get(anio),
                "citas_por_doc": citas_doc_x_anio.get(anio),
                "categorias": cats_x_anio.get(anio, []),
            }
            for anio in all_years
        ]

    def scrapear_issns(self, issns: List[str]) -> List[dict]:
        resultados = []
        no_encontrados = []

        for issn in issns:
            logger.info(f"Procesando ISSN {issn}...")
            source_id = self.buscar_source_id(issn)
            if not source_id:
                logger.warning(f"ISSN {issn} no encontrado en SCImago")
                no_encontrados.append(issn)
                continue

            self._sleep()

            datos = self.scrapear_journal(source_id)
            if datos:
                datos["issn_buscado"] = self._normalizar_issn(issn)
                resultados.append(datos)
                n_metricas = len(datos.get("metricas", []))
                logger.info(f"OK {issn} → {datos.get('titulo')} ({n_metricas} años de métricas)")
            else:
                logger.warning(f"No se pudo scrapear journal para ISSN {issn} (source_id={source_id})")
                no_encontrados.append(issn)

            self._sleep()

        if no_encontrados:
            logger.warning(f"ISSNs no encontrados ({len(no_encontrados)}): {', '.join(no_encontrados)}")

        return resultados