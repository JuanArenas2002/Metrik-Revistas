import re
import time
import random
from typing import Optional

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager


BASE_LIST_URL = "https://scienti.minciencias.gov.co/publindex/#/revistasPublindex/clasificacion"
BASE_URL      = "https://scienti.minciencias.gov.co/publindex/"
CATEGORIAS_VALIDAS = ["A1", "A2", "B", "C"]

_RE_ISSN      = re.compile(r"\b(\d{4}-\d{3}[\dX])\b", re.IGNORECASE)
_RE_EMAIL_IN  = re.compile(r"[\w.+\-]+@[\w.\-]+\.\w{2,}", re.IGNORECASE)  # busca en texto
# URLs: http(s)://, www., o bare-domain sin espacios (revistascientificas.cuc.edu.co/...)
_RE_URL       = re.compile(r"^(https?://|www\.)?[a-zA-Z0-9][\w\-.]*\.[a-zA-Z]{2,}(/\S*)?$", re.IGNORECASE)
# Teléfonos: acepta (4) 219 5915 | (571) 3208320 | +57 3001234567 | 3208320 ext2469 | 7480333/6500000
_RE_PHONE     = re.compile(r"^\(?\+?[\d(][\d\s\-()+./]*(\s*ext[\s.]*\d+)?$", re.IGNORECASE)
_KW_ADDR  = re.compile(
    r"\b(cra\.?|cr\b|carrera|calle|cl\.?|cll\.?|av\.?\b|avenida|diagonal|transversal|"
    r"no\.|n°|bloque|edificio|of\.?|oficina|piso|apartado|km\.?\b|kil[oó]metros?|"
    r"circular|carr\b|v[ií]a\b)",
    re.IGNORECASE,
)
# Abreviatura corta (1-5 letras) seguida de número → dirección (Cr 56C, Cll 73, Av 5)
_RE_ADDR_ABBR = re.compile(r"^\w{1,5}\.?\s+\d", re.IGNORECASE)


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


def _delay(min_s: float = 3.0, max_s: float = 6.0):
    time.sleep(random.uniform(min_s, max_s))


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


def _navegar_categoria(driver: webdriver.Chrome, categoria: str) -> None:
    """Carga la base primero (Angular bootstrap), luego la ruta de categoría."""
    driver.get(BASE_URL)
    time.sleep(4)
    driver.get(f"{BASE_LIST_URL}/{categoria}")
    _esperar_angular(driver, extra=4)


# ── Parseo de body text de la lista ──────────────────────────────────────── #

def _parsear_issns(issn_linea: str) -> list[str]:
    issns: list[str] = []
    raw = re.sub(r"^ISSN\s*", "", issn_linea, flags=re.IGNORECASE).strip()
    for parte in re.split(r"[,\s]+", raw):
        parte = parte.strip().upper()
        if not parte:
            continue
        if len(parte) == 8:
            issns.append(f"{parte[:4]}-{parte[4:]}")
        elif _RE_ISSN.match(parte):
            issns.append(parte)
    return list(dict.fromkeys(issns))


def _es_direccion(linea: str) -> bool:
    linea = linea.strip()
    return bool(_KW_ADDR.search(linea)) or bool(_RE_ADDR_ABBR.match(linea))


def _es_telefono(linea: str) -> bool:
    return bool(_RE_PHONE.match(linea.strip()))


def _es_url(linea: str) -> bool:
    """True si la línea es una URL (con o sin protocolo, sin espacios, sin @)."""
    linea = linea.strip()
    if not linea or " " in linea or "@" in linea:
        return False
    return bool(_RE_URL.match(linea))


def _es_email(linea: str) -> bool:
    """True si la línea contiene al menos un email (acepta múltiples separados por ; o ,)."""
    linea = linea.strip()
    if _es_url(linea):
        return False
    return bool(_RE_EMAIL_IN.search(linea))


def _extraer_email(linea: str) -> Optional[str]:
    """Retorna el primer email encontrado en la línea."""
    m = _RE_EMAIL_IN.search(linea.strip())
    return m.group(0) if m else None


def _parsear_revistas_desde_texto(body_texto: str, categoria: str) -> list[dict]:
    """
    Extrae datos básicos de todas las revistas desde el body text
    de la página de lista. No navega a páginas de detalle.
    """
    lines = [l.strip() for l in body_texto.split("\n") if l.strip()]

    # Encontrar inicio real de la lista (después del encabezado de categoría)
    start = 0
    for i, line in enumerate(lines):
        if re.search(rf"categor[ií]a\s+{re.escape(categoria)}\s*:", line, re.IGNORECASE):
            start = i + 1
            break

    revistas: list[dict] = []
    i = start

    while i < len(lines):
        # Detectar inicio de revista: línea seguida de "ISSN ..."
        if i + 1 < len(lines) and lines[i + 1].upper().startswith("ISSN"):
            nombre   = lines[i]
            issns    = _parsear_issns(lines[i + 1])
            j        = i + 2

            # Saltar etiqueta "Instituciones editoras"
            if j < len(lines) and "instituciones" in lines[j].lower():
                j += 1

            instituciones: list[str] = []
            email:    Optional[str]  = None
            url_web:  Optional[str]  = None

            while j < len(lines):
                linea = lines[j]

                # ¿Empieza la siguiente revista?
                if j + 1 < len(lines) and lines[j + 1].upper().startswith("ISSN"):
                    break

                if _es_email(linea):
                    if email is None:
                        email = _extraer_email(linea)
                elif _es_url(linea):
                    url_web = linea
                    j += 1
                    break
                elif _es_telefono(linea) or _es_direccion(linea):
                    pass  # ignorar dirección y teléfono
                else:
                    # Solo agregar como institución si aún no tenemos email/url
                    if email is None and url_web is None:
                        instituciones.append(linea.strip().upper())

                j += 1

            revistas.append({
                "nombre":               nombre,
                "issns":                issns,
                "instituciones":        instituciones,
                "email":                email,
                "url_web":              url_web,
                "clasificacion_actual": categoria,
                "historial":            [],
            })
            i = j
        else:
            i += 1

    return revistas


# ── Historial desde página de detalle ────────────────────────────────────── #

def _links_detalle(driver: webdriver.Chrome) -> list:
    """Retorna todos los elementos <a> que apuntan a la página de detalle."""
    return [
        a for a in driver.find_elements(By.TAG_NAME, "a")
        if "revistasPublindex/detalle" in (a.get_attribute("href") or "")
    ]


def _extraer_historial_completo(driver: webdriver.Chrome) -> list[dict]:
    """Extrae el historial de la página de detalle, paginando si hay más de una página."""
    historial: list[dict] = []
    vistos:    set[tuple] = set()
    pagina = 1

    while True:
        # La tabla de historial tiene encabezados IBN / Clasificación / ISSN / Vigencia
        filas_nueva = []
        try:
            for tabla in driver.find_elements(By.TAG_NAME, "table"):
                encabezados = [
                    th.text.strip().lower()
                    for th in tabla.find_elements(By.TAG_NAME, "th")
                ]
                if not any("ibn" in h or "clasificaci" in h for h in encabezados):
                    continue
                for fila in tabla.find_elements(By.TAG_NAME, "tr"):
                    celdas = fila.find_elements(By.TAG_NAME, "td")
                    if len(celdas) >= 4:
                        ibn   = celdas[0].text.strip() or None
                        clas  = celdas[1].text.strip() or None
                        issn  = celdas[2].text.strip() or None
                        vig   = celdas[3].text.strip() or None
                        clave = (ibn, vig)
                        if (ibn or clas) and clave not in vistos:
                            vistos.add(clave)
                            filas_nueva.append({"ibn": ibn, "clasificacion": clas, "issn": issn, "vigencia": vig})
                break
        except Exception:
            pass

        historial.extend(filas_nueva)
        print(f"[PUBLINDEX] Historial pág {pagina}: {len(filas_nueva)} filas")

        # Paginar historial (PrimeNG ui-paginator)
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


# ── Paginación de la lista ────────────────────────────────────────────────── #

def _esperar_links_detalle(driver: webdriver.Chrome, minimo: int = 1, timeout: int = 30) -> int:
    """Espera hasta que haya al menos `minimo` links de detalle. Retorna cuántos encontró."""
    for _ in range(timeout):
        n = len(_links_detalle(driver))
        if n >= minimo:
            return n
        time.sleep(1)
    return len(_links_detalle(driver))


def _ir_a_pagina_lista(driver: webdriver.Chrome, pagina: int) -> None:
    """Navegar directamente a la página N del PrimeNG paginator (1-indexed)."""
    if pagina <= 1:
        return
    # Click directo sobre el número de página si está visible
    try:
        for btn in driver.find_elements(By.CSS_SELECTOR, "a.ui-paginator-page, span.ui-paginator-page"):
            if btn.text.strip() == str(pagina) and btn.is_displayed():
                btn.click()
                _esperar_links_detalle(driver, minimo=1, timeout=20)
                return
    except Exception:
        pass
    # Fallback: clicks consecutivos
    for _ in range(pagina - 1):
        _click_siguiente_pagina_lista(driver)


def _click_siguiente_pagina_lista(driver: webdriver.Chrome) -> bool:
    """Click en siguiente página de la lista (PrimeNG ui-paginator). Retorna True si avanzó."""
    selectores = [
        "a.ui-paginator-next:not(.ui-state-disabled)",
        "span.ui-paginator-next:not(.ui-state-disabled)",
        "[class*='ui-paginator-next']:not([class*='ui-state-disabled'])",
    ]
    for sel in selectores:
        try:
            btn = driver.find_element(By.CSS_SELECTOR, sel)
            if btn.is_displayed():
                btn.click()
                _esperar_angular(driver, extra=2)
                return True
        except Exception:
            continue
    return False


# ── Punto de entrada público ──────────────────────────────────────────────── #

def scrape_publindex(
    categorias: list[str],
    callback_guardar=None,
) -> dict:
    """
    Scrape Publindex para las categorías indicadas.

    Estrategia:
      1. Parsear body text de cada página de lista → datos básicos de la revista
         (nombre, ISSNs, instituciones, email, URL web).
      2. Por cada revista en la página: click en su link de detalle →
         extraer historial de clasificación → volver a la lista.
      3. Guardar via callback_guardar(datos) después de cada revista.

    Args:
        categorias: subset de ["A1","A2","B","C"]
        callback_guardar: función(datos_revista) llamada tras scrape de cada revista.

    Returns:
        {categoria: {total, exitosas, errores}}
    """
    invalidas = [c for c in categorias if c not in CATEGORIAS_VALIDAS]
    if invalidas:
        raise ValueError(f"Categorías inválidas: {invalidas}. Válidas: {CATEGORIAS_VALIDAS}")

    estadisticas: dict[str, dict] = {}
    driver = _build_driver()

    try:
        for idx_cat, categoria in enumerate(categorias):
            print(f"\n[PUBLINDEX] ══ Iniciando categoría {categoria} ══")
            stats = {"total": 0, "exitosas": 0, "errores": 0}
            estadisticas[categoria] = stats

            _navegar_categoria(driver, categoria)
            pagina = 1
            procesadas: set[str] = set()

            while True:
                body_texto = driver.find_element(By.TAG_NAME, "body").text
                revistas_pagina = _parsear_revistas_desde_texto(body_texto, categoria)
                print(f"[PUBLINDEX] {categoria} pág {pagina}: {len(revistas_pagina)} revistas parseadas")

                nombres_pagina = {r["nombre"] for r in revistas_pagina}
                if nombres_pagina and nombres_pagina.issubset(procesadas):
                    print(f"[PUBLINDEX] Fin de categoría {categoria} (página repetida, stop)")
                    break

                revistas_pagina = [r for r in revistas_pagina if r["nombre"] not in procesadas]

                detalle_els = _links_detalle(driver)
                print(f"[PUBLINDEX] Links detalle encontrados: {len(detalle_els)}")

                for idx, revista in enumerate(revistas_pagina):
                    stats["total"] += 1
                    try:
                        if idx < len(detalle_els):
                            detalle_els[idx].click()
                            _esperar_angular(driver, extra=3)
                            revista["historial"] = _extraer_historial_completo(driver)

                            url_lista = f"{BASE_LIST_URL}/{categoria}"
                            driver.get(url_lista)
                            _esperar_angular(driver, extra=3)
                            _ir_a_pagina_lista(driver, pagina)
                            _esperar_links_detalle(driver, minimo=len(revistas_pagina), timeout=30)
                            detalle_els = _links_detalle(driver)
                        else:
                            print(f"[PUBLINDEX] Sin link detalle para '{revista['nombre']}'")

                        print(
                            f"[PUBLINDEX] '{revista['nombre']}' | "
                            f"ISSNs={revista['issns']} | "
                            f"inst={len(revista['instituciones'])} | "
                            f"hist={len(revista['historial'])}"
                        )

                        procesadas.add(revista["nombre"])
                        if callback_guardar:
                            callback_guardar(revista)
                        stats["exitosas"] += 1

                    except Exception as e:
                        print(f"[PUBLINDEX] Error en '{revista.get('nombre')}': {e}")
                        stats["errores"] += 1
                        try:
                            _navegar_categoria(driver, categoria)
                            _ir_a_pagina_lista(driver, pagina)
                            detalle_els = _links_detalle(driver)
                        except Exception:
                            pass

                    if idx < len(revistas_pagina) - 1:
                        _delay(2.5, 5.0)

                if not _click_siguiente_pagina_lista(driver):
                    break
                pagina += 1
                _delay(2.0, 4.0)

            if idx_cat < len(categorias) - 1:
                pausa = random.uniform(15, 25)
                print(f"[PUBLINDEX] Pausa entre categorías: {pausa:.1f}s")
                time.sleep(pausa)

    finally:
        driver.quit()

    return estadisticas
