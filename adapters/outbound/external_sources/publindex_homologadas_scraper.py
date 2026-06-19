"""Scraper de revistas homologadas de Publindex.

URL destino: scienti.minciencias.gov.co/publindex/#/revistasHomologadas/detalle/{id}
Rango de IDs explorado: 1 – 99999 (se configuran id_desde / id_hasta).
Los IDs sin datos se saltan automáticamente.
"""
import logging
import re
import time
import random
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Callable, Optional

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager

logger = logging.getLogger(__name__)

BASE_URL = "https://scienti.minciencias.gov.co/publindex/"
_DETALLE = BASE_URL + "#/revistasHomologadas/detalle/{id}"

_RE_ISSN = re.compile(r"\b(\d{4}-\d{3}[\dX])\b", re.IGNORECASE)
# ISSNs sin guion tal como los muestra la página: "17943108, 2311777X  TITULO"
# El dígito de control puede ser X (ej. 2311777X)
_RE_LINEA_REVISTA = re.compile(
    r"^(\d{7}[\dX])(?:[,\s]+(\d{7}[\dX]))?\s{2,}(.+)$",
    re.MULTILINE | re.IGNORECASE,
)


# ── Driver ────────────────────────────────────────────────────────────────── #

def _build_driver() -> webdriver.Chrome:
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)


def _esperar_angular(driver: webdriver.Chrome, extra: float = 2.0) -> None:
    try:
        WebDriverWait(driver, 20).until(lambda d: d.execute_script(
            "try { return angular.element(document.body)"
            ".injector().get('$http').pendingRequests.length === 0; }"
            "catch(e) { return true; }"
        ))
    except Exception:
        pass
    time.sleep(extra)


def _delay(min_s: float = 1.5, max_s: float = 3.5) -> None:
    time.sleep(random.uniform(min_s, max_s))


# ── Parseo de página ──────────────────────────────────────────────────────── #

def _extraer_primer_issn(texto: str) -> Optional[str]:
    m = _RE_ISSN.search(texto)
    return m.group(1).upper() if m else None


_TEXTO_NAV = "aplicativos para ingreso y actualización de información"

def _pagina_vacia(driver: webdriver.Chrome) -> bool:
    """True si la página no tiene datos reales de revista homologada.

    Una página válida DEBE tener al menos uno de:
      - Una tabla con encabezado de calificación/vigencia
      - Un ISSN real (patrón NNNN-NNNX)
    El texto de navegación genérico de la app no cuenta.
    """
    try:
        # Verificar tabla con columnas de calificación Y al menos una fila de datos
        for tabla in driver.find_elements(By.TAG_NAME, "table"):
            ths = [th.text.strip().lower() for th in tabla.find_elements(By.TAG_NAME, "th")]
            if any("calific" in h or "vigencia" in h for h in ths):
                filas_datos = [r for r in tabla.find_elements(By.TAG_NAME, "tr")
                               if r.find_elements(By.TAG_NAME, "td")]
                if filas_datos:
                    return False  # página válida: tabla con datos reales

        # Verificar ISSN en el body (excluyendo texto genérico de nav)
        body = driver.find_element(By.TAG_NAME, "body").text
        # Quitar texto de navegación para no confundirse
        body_limpio = body.replace(_TEXTO_NAV, "").replace(_TEXTO_NAV.title(), "")
        if _RE_ISSN.search(body_limpio):
            return False  # página válida: tiene ISSN

        return True  # ni tabla ni ISSN → vacía

    except Exception:
        return True


def _fmt_issn(raw: str) -> str:
    """Convierte '17943108' → '1794-3108', '2311777X' → '2311-777X'."""
    raw = raw.strip().upper()
    return f"{raw[:4]}-{raw[4:]}" if len(raw) == 8 else raw


def _extraer_issns_y_titulo(driver: webdriver.Chrome) -> tuple[Optional[str], Optional[str], Optional[str]]:
    """
    Devuelve (titulo, issn_print, issn_e).

    La página muestra los ISSNs SIN guion en la misma línea que el título:
        17943108, 22565531  REVISTA CRIMINALIDAD
    """
    titulo:     Optional[str] = None
    issn_print: Optional[str] = None
    issn_e:     Optional[str] = None

    try:
        body_text = driver.find_element(By.TAG_NAME, "body").text

        # Patrón principal: "ISSN1[, ISSN2]  TITULO"
        m = _RE_LINEA_REVISTA.search(body_text)
        if m:
            issn_print = _fmt_issn(m.group(1))
            issn_e     = _fmt_issn(m.group(2)) if m.group(2) else None
            titulo     = m.group(3).strip() or None
            return titulo, issn_print, issn_e

        # Fallback: ISSN con guion clásico (NNNN-NNNN)
        all_issns = _RE_ISSN.findall(body_text)
        unique = list(dict.fromkeys(i.upper() for i in all_issns))
        if unique:
            issn_print = unique[0]
        if len(unique) > 1:
            issn_e = unique[1]

    except Exception as err:
        logger.debug(f"Error extrayendo ISSNs/titulo: {err}")

    return titulo, issn_print, issn_e


def _extraer_historial(driver: webdriver.Chrome) -> list[dict]:
    """
    Extrae el historial de calificaciones de la tabla de homologación.
    Columnas esperadas: Calificación / Vigencia / Sires
    Pagina con PrimeNG si hay más de una página.
    """
    historial: list[dict] = []
    vistos:    set[tuple] = set()
    pagina = 1

    while True:
        filas_nuevas: list[dict] = []
        try:
            for tabla in driver.find_elements(By.TAG_NAME, "table"):
                encabezados = [
                    th.text.strip().lower()
                    for th in tabla.find_elements(By.TAG_NAME, "th")
                ]
                # Buscar tabla con encabezado de calificación y/o vigencia
                if not any("calific" in h or "vigencia" in h for h in encabezados):
                    continue

                for fila in tabla.find_elements(By.TAG_NAME, "tr"):
                    celdas = fila.find_elements(By.TAG_NAME, "td")
                    if len(celdas) >= 2:
                        calificacion = celdas[0].text.strip() or None
                        vigencia     = celdas[1].text.strip() or None
                        sires        = celdas[2].text.strip() if len(celdas) >= 3 else None

                        clave = (calificacion, vigencia)
                        if calificacion and clave not in vistos:
                            vistos.add(clave)
                            filas_nuevas.append({
                                "calificacion": calificacion,
                                "vigencia":     vigencia,
                                "sires":        sires or None,
                            })
                break  # solo la primera tabla que coincide

        except Exception:
            pass

        historial.extend(filas_nuevas)
        logger.debug(f"Historial pág {pagina}: {len(filas_nuevas)} filas")

        # PrimeNG paginator → avanzar
        avanzado = False
        for sel in [
            "a.ui-paginator-next:not(.ui-state-disabled)",
            "span.ui-paginator-next:not(.ui-state-disabled)",
            "[class*='ui-paginator-next']:not([class*='ui-state-disabled'])",
        ]:
            try:
                btn = driver.find_element(By.CSS_SELECTOR, sel)
                if btn.is_displayed():
                    btn.click()
                    _esperar_angular(driver, extra=1.5)
                    avanzado = True
                    break
            except Exception:
                continue

        if not avanzado:
            break
        pagina += 1

    return historial


# ── Punto de entrada público ──────────────────────────────────────────────── #

def _scrape_rango_worker(
    id_desde: int,
    id_hasta: int,
    worker_id: int,
    callback_guardar: Callable[[dict], None],
) -> dict:
    """Corre en un thread independiente con su propio Chrome driver."""
    logger_w = logging.getLogger(f"{__name__}.w{worker_id}")
    # Stagger para que no todos lancen Chrome al mismo tiempo
    time.sleep(worker_id * 4)
    logger_w.info(f"[W{worker_id}] Iniciando rango {id_desde}–{id_hasta}")
    stats = scrape_publindex_homologadas(id_desde, id_hasta, callback_guardar=callback_guardar)
    logger_w.info(f"[W{worker_id}] Finalizado: {stats}")
    return stats


def scrape_publindex_homologadas_parallel(
    id_desde: int,
    id_hasta: int,
    callback_guardar: Callable[[dict], None],
    num_workers: int = 4,
) -> dict:
    """
    Divide el rango en num_workers chunks y los ejecuta en threads paralelos,
    cada uno con su propio Chrome driver. La BD es thread-safe (ThreadedConnectionPool).
    """
    total = id_hasta - id_desde + 1
    chunk = (total + num_workers - 1) // num_workers  # ceil

    rangos = []
    for i in range(num_workers):
        desde = id_desde + i * chunk
        hasta  = min(id_desde + (i + 1) * chunk - 1, id_hasta)
        if desde <= id_hasta:
            rangos.append((desde, hasta, i + 1))

    logger.info(
        f"[PUBLINDEX-HOM] Paralelo: {len(rangos)} workers — "
        + " | ".join(f"W{r[2]}: {r[0]}–{r[1]}" for r in rangos)
    )

    resultados: list[dict] = []
    with ThreadPoolExecutor(max_workers=len(rangos)) as executor:
        futures = {
            executor.submit(_scrape_rango_worker, r[0], r[1], r[2], callback_guardar): r
            for r in rangos
        }
        for future in as_completed(futures):
            rango = futures[future]
            try:
                resultados.append(future.result())
            except Exception as err:
                logger.error(f"[PUBLINDEX-HOM] Worker {rango[2]} ({rango[0]}–{rango[1]}) falló: {err}")
                resultados.append({"guardadas": 0, "vacias": 0, "errores": 1})

    return {
        "guardadas": sum(r.get("guardadas", 0) for r in resultados),
        "vacias":    sum(r.get("vacias", 0) for r in resultados),
        "errores":   sum(r.get("errores", 0) for r in resultados),
    }


def scrape_publindex_homologadas(
    id_desde: int,
    id_hasta: int,
    callback_guardar: Callable[[dict], None],
) -> dict:
    """
    Itera los IDs de revistas homologadas de Publindex desde id_desde hasta id_hasta.
    Por cada ID con datos extrae: homologada_id, titulo, issn_print, issn_e, historial.
    Llama a callback_guardar(datos) para cada revista encontrada.

    Retorna {"guardadas": N, "vacias": N, "errores": N}.
    """
    guardadas = 0
    vacias    = 0
    errores   = 0
    total     = id_hasta - id_desde + 1

    driver = _build_driver()
    try:
        # Carga inicial del app Angular
        driver.get(BASE_URL)
        time.sleep(5)

        for idx, hom_id in enumerate(range(id_desde, id_hasta + 1), start=1):
            if idx % 25 == 0 or idx == 1:
                logger.info(
                    f"[PUBLINDEX-HOM] {idx}/{total} — id={hom_id} "
                    f"guardadas={guardadas} vacias={vacias} errores={errores}"
                )

            url_detalle = _DETALLE.format(id=hom_id)
            try:
                driver.get(url_detalle)
                time.sleep(1.0)
                driver.refresh()              # "actualizar" — fuerza Angular a cargar el nuevo ID
                _esperar_angular(driver, extra=2.5)

                if _pagina_vacia(driver):
                    vacias += 1
                    continue

                titulo, issn_print, issn_e = _extraer_issns_y_titulo(driver)
                historial = _extraer_historial(driver)

                if not historial and issn_print is None and issn_e is None:
                    # Página cargó algo pero no tiene datos útiles
                    vacias += 1
                    continue

                datos = {
                    "homologada_id": hom_id,
                    "titulo":        titulo,
                    "issn_print":    issn_print,
                    "issn_e":        issn_e,
                    "historial":     historial,
                }
                logger.debug(
                    f"[PUBLINDEX-HOM] id={hom_id} titulo={titulo!r} "
                    f"issn_print={issn_print} issn_e={issn_e} hist={len(historial)}"
                )

                try:
                    callback_guardar(datos)
                    guardadas += 1
                except Exception as err:
                    logger.warning(f"[PUBLINDEX-HOM] Error guardando id={hom_id}: {err}")
                    errores += 1

            except Exception as err:
                logger.warning(f"[PUBLINDEX-HOM] Error procesando id={hom_id}: {err}")
                errores += 1
                # Recargar app base tras error inesperado
                try:
                    driver.get(BASE_URL)
                    time.sleep(4)
                except Exception:
                    pass

            _delay(1.0, 2.5)

    finally:
        driver.quit()

    logger.info(
        f"[PUBLINDEX-HOM] Finalizado — guardadas={guardadas} vacias={vacias} errores={errores}"
    )
    return {"guardadas": guardadas, "vacias": vacias, "errores": errores}
