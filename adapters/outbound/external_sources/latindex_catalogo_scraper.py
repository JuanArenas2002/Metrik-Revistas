"""Scraper del catálogo completo de Latindex por país."""
import json
import logging
import random
import time
from typing import Callable, Dict, List, Optional

import requests
from bs4 import BeautifulSoup

from adapters.outbound.external_sources.latindex_excel_adapter import parsear_indizaciones

logger = logging.getLogger(__name__)

_BASE = "https://www.latindex.org"
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "es-CO,es;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "same-origin",
    "Sec-Fetch-User": "?1",
}

# idMod=1 → Catálogo Latindex  |  idMod=0 → Directorio
_ID_MOD = 1

PAISES: Dict[str, int] = {
    "Argentina":                  3,
    "Bahamas":                    5,
    "Barbados":                   6,
    "Belice":                     7,
    "Bolivia":                    8,
    "Brasil":                     9,
    "Colombia":                  10,
    "Costa Rica":                11,
    "Cuba":                      12,
    "Chile":                     13,
    "República Dominicana":      15,
    "Ecuador":                   16,
    "España":                    17,
    "Guatemala":                 21,
    "Guyana":                    23,
    "Honduras":                  24,
    "Organismos Internacionales": 26,
    "Jamaica":                   27,
    "México":                    29,
    "Nicaragua":                 32,
    "Panamá":                    33,
    "Paraguay":                  34,
    "Perú":                      35,
    "Puerto Rico":               36,
    "Portugal":                  37,
    "El Salvador":               38,
    "Trinidad y Tobago":         40,
    "Uruguay":                   41,
    "Venezuela":                 43,
    "Surinam":                   51,
}


def _fetch_folios_pais(session: requests.Session, id_pais: int) -> List[str]:
    """Pagina el listado del catálogo para un país y devuelve todos los folios."""
    folios: List[str] = []
    pagina = 1
    while True:
        url = (
            f"{_BASE}/latindex/revistasPais"
            f"?idPais={id_pais}&idMod={_ID_MOD}"
            f"&pagina={pagina}&page={pagina}"
        )
        try:
            resp = session.get(url, timeout=25, headers={"Referer": f"{_BASE}/latindex/home"})
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            items = soup.find_all("div", class_="found-item")
            if not items:
                break
            for item in items:
                link = item.find("a", class_="notranslate")
                if link:
                    href = link.get("href", "")
                    if "/ficha/" in href:
                        folio = href.split("/ficha/")[-1].split("?")[0].strip()
                        if folio:
                            folios.append(folio)
        except Exception as err:
            logger.warning(f"Error paginando idPais={id_pais} pagina={pagina}: {err}")
            break
        pagina += 1
        time.sleep(random.uniform(0.4, 0.9))
    return folios


def _nueva_sesion() -> requests.Session:
    s = requests.Session()
    s.headers.update(_HEADERS)
    return s


def _parse_ficha(session: requests.Session, folio: str, reintentos: int = 3) -> Optional[dict]:
    """Descarga y parsea la ficha de una revista del catálogo. Reintenta ante errores de red."""
    url = f"{_BASE}/latindex/ficha/{folio}"
    referer = f"{_BASE}/latindex/revistasPais"
    for intento in range(reintentos):
        try:
            if intento > 0:
                espera = 8 * (2 ** intento) + random.uniform(1, 4)
                logger.info(f"Reintento {intento}/{reintentos} folio={folio} — esperando {espera:.1f}s")
                time.sleep(espera)
                session = _nueva_sesion()

            resp = session.get(url, timeout=30, headers={"Referer": referer})
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            registro = soup.find("div", id="datos-reg-completo")
            if not registro:
                return None

            raw: Dict[str, str] = {}
            url_revista: Optional[str] = None

            for tabla in registro.find_all("table"):
                for fila in tabla.find_all("tr"):
                    th = fila.find("th")
                    td = fila.find("td")
                    if not (th and td):
                        continue
                    key = th.get_text(strip=True)
                    val = td.get_text(" ", strip=True).replace("¡Copiado!", "").strip()
                    raw[key] = val
                    if "URL" in key or "url" in key.lower():
                        a = td.find("a")
                        url_revista = (a.get("href") or a.get_text(strip=True)) if a else (val or None)

            return _map_ficha(raw, folio, url_revista)

        except Exception as err:
            logger.warning(f"Error parseando ficha folio={folio} (intento {intento + 1}): {err}")
            if intento == reintentos - 1:
                return None
    return None


def _es_si(val: Optional[str]) -> bool:
    if not val:
        return False
    return str(val).strip().lower() in ("sí", "si", "yes", "y", "true", "1")


def _entero(val: Optional[str]) -> Optional[int]:
    try:
        v = int(str(val).strip())
        return None if v == 9999 else v
    except Exception:
        return None


def _limpiar(val: Optional[str]) -> Optional[str]:
    if not val:
        return None
    return str(val).strip() or None


def _map_ficha(raw: Dict[str, str], folio: str, url_revista: Optional[str]) -> dict:
    return {
        "folio":                  folio,
        "titulo":                 _limpiar(raw.get("Título clave:")),
        "titulo_abreviado":       _limpiar(raw.get("Título abreviado:")),
        "pais":                   _limpiar(raw.get("País:")),
        "pais_revista":           _limpiar(raw.get("País de la revista:")),
        "situacion":              _limpiar(raw.get("Situación:")),
        "anio_inicio":            _entero(raw.get("Año de inicio:")),
        "anio_termino":           _entero(raw.get("Año de término:")),
        "frecuencia":             _limpiar(raw.get("Frecuencia:")),
        "otros_titulos":          _limpiar(raw.get("Otros títulos:")),
        "issn":                   _limpiar(raw.get("ISSN:")),
        "eissn":                  _limpiar(
                                      raw.get("ISSN electrónico:")
                                      or raw.get("eISSN:")
                                      or raw.get("ISSN-e:")
                                  ),
        "idioma":                 _limpiar(raw.get("Idioma:")),
        "tema":                   _limpiar(raw.get("Tema:")),
        "subtema":                _limpiar(raw.get("Subtema:")),
        "organismo_responsable":  _limpiar(raw.get("Organismo responsable:")),
        "editorial":              _limpiar(raw.get("Editorial:")),
        "ciudad":                 _limpiar(raw.get("Ciudad:")),
        "estado_provincia":       _limpiar(raw.get("Estado/Provincia/Departamento:")),
        "correo":                 _limpiar(raw.get("Correo:")),
        "datos_contacto":         _limpiar(raw.get("Datos de contacto:")),
        "naturaleza_publicacion": _limpiar(raw.get("Naturaleza de la publicación:")),
        "naturaleza_organismo":   _limpiar(raw.get("Naturaleza del organismo responsable:")),
        "indizaciones":           parsear_indizaciones(raw.get("Indizaciones:")),
        "derechos_uso":           _limpiar(raw.get("Derechos de uso:")),
        "cargos":                 _limpiar(raw.get("Cargos:")),
        "arbitrada":              _es_si(raw.get("Revista arbitrada:")),
        "acceso_abierto":         _es_si(raw.get("Revista de acceso abierto:")),
        "centro_acopio":          _limpiar(raw.get("Centro de acopio:")),
        "fecha_ingreso":          _limpiar(raw.get("Fecha de ingreso:")),
        "fecha_modificacion":     _limpiar(raw.get("Fecha de última modificación:")),
        "notas":                  _limpiar(raw.get("Notas:")),
        "titulo_anterior":        _limpiar(raw.get("Título anterior:")),
        "titulo_posterior":       _limpiar(raw.get("Título posterior:")),
        "url_revista":            url_revista,
        "en_catalogo":            True,
    }


def scrape_latindex_catalogo(
    pais_ids: Optional[List[int]],
    callback_guardar: Callable[[dict], None],
) -> dict:
    """
    Scraping del catálogo Latindex por lista de idPais.
    Si pais_ids es None o vacío usa todos los países definidos en PAISES.
    Devuelve {"guardadas": N, "errores": N, "paises_procesados": N}.
    """
    ids = pais_ids if pais_ids else list(PAISES.values())
    guardadas = 0
    errores = 0
    errores_consecutivos = 0
    paises_procesados = 0
    total_paises = len(ids)

    session = _nueva_sesion()

    for idx_pais, id_pais in enumerate(ids, start=1):
        nombre = next((k for k, v in PAISES.items() if v == id_pais), f"idPais={id_pais}")
        logger.info(f"[{idx_pais}/{total_paises}] Iniciando {nombre} (idPais={id_pais})")

        folios = _fetch_folios_pais(session, id_pais)
        total_folios = len(folios)
        logger.info(f"[{idx_pais}/{total_paises}] {nombre}: {total_folios} revistas encontradas")

        # Pausa + sesión nueva entre listado y fichas
        time.sleep(random.uniform(6.0, 12.0))
        session = _nueva_sesion()

        # URL de listado del país para simular navegación "atrás"
        listing_url = (
            f"{_BASE}/latindex/revistasPais"
            f"?idPais={id_pais}&idMod={_ID_MOD}&pagina=1&page=1"
        )
        # Tamaño de lote: cada BATCH_SIZE fichas volvemos al listado
        BATCH_SIZE = 10

        for idx_folio, folio in enumerate(folios, start=1):
            if idx_folio % 50 == 0 or idx_folio == 1 or idx_folio == total_folios:
                logger.info(
                    f"[{idx_pais}/{total_paises}] {nombre}: "
                    f"procesando {idx_folio}/{total_folios} — "
                    f"guardadas={guardadas} errores={errores}"
                )

            # Cada BATCH_SIZE fichas: visitar listado + pausa larga (simula "atrás")
            if idx_folio > 1 and (idx_folio - 1) % BATCH_SIZE == 0:
                pausa = random.uniform(15.0, 30.0)
                logger.info(
                    f"[{idx_pais}/{total_paises}] {nombre}: "
                    f"lote {(idx_folio - 1) // BATCH_SIZE} completado "
                    f"— pausa {pausa:.0f}s + visita listado"
                )
                time.sleep(pausa)
                try:
                    session.get(listing_url, timeout=20,
                                headers={"Referer": f"{_BASE}/latindex/home"})
                except Exception:
                    session = _nueva_sesion()
                time.sleep(random.uniform(3.0, 6.0))

            datos = _parse_ficha(session, folio)
            if datos is None:
                errores += 1
                errores_consecutivos += 1
                logger.warning(
                    f"[{idx_pais}/{total_paises}] {nombre}: "
                    f"folio={folio} sin datos ({idx_folio}/{total_folios})"
                )
                if errores_consecutivos >= 3:
                    pausa = random.uniform(45.0, 90.0)
                    logger.info(
                        f"[{idx_pais}/{total_paises}] {errores_consecutivos} errores consecutivos "
                        f"— pausa larga {pausa:.0f}s"
                    )
                    time.sleep(pausa)
                    session = _nueva_sesion()
                    errores_consecutivos = 0
                continue

            errores_consecutivos = 0
            try:
                callback_guardar(datos)
                guardadas += 1
            except Exception as err:
                logger.warning(f"Error guardando folio={folio}: {err}")
                errores += 1
            time.sleep(random.uniform(2.0, 4.0))

        paises_procesados += 1
        logger.info(
            f"[{idx_pais}/{total_paises}] {nombre} completado — "
            f"{total_folios} fichas · guardadas={guardadas} errores={errores}"
        )
        time.sleep(random.uniform(1.0, 2.5))

    return {"guardadas": guardadas, "errores": errores, "paises_procesados": paises_procesados}
