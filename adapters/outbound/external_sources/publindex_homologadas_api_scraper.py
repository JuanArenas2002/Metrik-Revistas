"""
Scraper de revistas homologadas de Publindex usando la API REST directa.
Sin Selenium, sin Chrome.

API: GET https://scienti.minciencias.gov.co/publindex/api/publico/revistasHomologadas/{id}
- 200 + lista  → datos válidos
- 204 / vacío  → ID sin datos, saltar
"""
import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Callable, Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)

_API = "https://scienti.minciencias.gov.co/publindex/api/publico/revistasHomologadas/{id}"
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept":  "application/json, text/plain, */*",
    "Referer": "https://scienti.minciencias.gov.co/publindex/",
}


def _build_session() -> requests.Session:
    session = requests.Session()
    session.headers.update(_HEADERS)
    retry = Retry(total=3, backoff_factor=1.0, status_forcelist=[429, 500, 502, 503, 504])
    adapter = HTTPAdapter(max_retries=retry, pool_connections=5, pool_maxsize=10)
    session.mount("https://", adapter)
    return session


def _fmt_issn(raw: str) -> str:
    raw = raw.strip().upper()
    return f"{raw[:4]}-{raw[4:]}" if len(raw) == 8 else raw


def _parse_issns(issns_str: str) -> tuple[Optional[str], Optional[str]]:
    parts = [p.strip() for p in issns_str.split(",") if p.strip()]
    issn_print = _fmt_issn(parts[0]) if len(parts) >= 1 else None
    issn_e     = _fmt_issn(parts[1]) if len(parts) >= 2 else None
    return issn_print, issn_e


def _fetch_homologada(hom_id: int, session: requests.Session) -> Optional[dict]:
    try:
        resp = session.get(_API.format(id=hom_id), timeout=15)
        if resp.status_code == 204 or not resp.content:
            return None
        if resp.status_code != 200:
            logger.warning(f"HTTP {resp.status_code} para id={hom_id}")
            return None
        data = resp.json()
        if not data:
            return None

        primer     = data[0]
        issn_print, issn_e = _parse_issns(primer.get("issns", ""))
        titulo     = primer.get("nombreRevista") or None

        historial = [
            {
                "calificacion": item.get("calificacion") or None,
                "vigencia":     item.get("vigencia") or None,
                "sires":        (item.get("sires") or "").strip() or None,
            }
            for item in data
        ]

        return {
            "homologada_id": hom_id,
            "titulo":        titulo,
            "issn_print":    issn_print,
            "issn_e":        issn_e,
            "historial":     historial,
        }

    except Exception as err:
        logger.debug(f"Error fetching id={hom_id}: {err}")
        return None


def _worker_batch(
    ids: list[int],
    worker_id: int,
    callback_guardar: Callable[[dict], None],
) -> dict:
    session   = _build_session()
    guardadas = vacias = errores = 0
    total     = len(ids)

    for idx, hom_id in enumerate(ids, start=1):
        if idx % 1000 == 0 or idx == 1:
            logger.info(
                f"[W{worker_id}] {idx}/{total} id={hom_id} "
                f"guardadas={guardadas} vacias={vacias} errores={errores}"
            )
        try:
            datos = _fetch_homologada(hom_id, session)
            if datos is None:
                vacias += 1
                continue
            try:
                callback_guardar(datos)
                guardadas += 1
            except Exception as err:
                logger.warning(f"[W{worker_id}] Error guardando id={hom_id}: {err}")
                errores += 1
        except Exception as err:
            logger.warning(f"[W{worker_id}] Error procesando id={hom_id}: {err}")
            errores += 1

    session.close()
    return {"guardadas": guardadas, "vacias": vacias, "errores": errores}


def scrape_publindex_homologadas_api(
    id_desde: int,
    id_hasta: int,
    callback_guardar: Callable[[dict], None],
    num_workers: int = 20,
) -> dict:
    """
    Scraper de homologadas sin Selenium.
    Divide los IDs entre num_workers threads HTTP paralelos.
    Con 20 workers y ~0.3s por request: ~67k IDs en ~17 minutos.
    """
    todos_ids = list(range(id_desde, id_hasta + 1))
    total     = len(todos_ids)
    chunk     = (total + num_workers - 1) // num_workers

    lotes = [todos_ids[i * chunk:(i + 1) * chunk] for i in range(num_workers) if i * chunk < total]

    logger.info(
        f"[PUBLINDEX-HOM-API] {total} IDs — {len(lotes)} workers — "
        + " | ".join(f"W{i+1}: {lote[0]}–{lote[-1]}" for i, lote in enumerate(lotes))
    )

    resultados: list[dict] = []
    with ThreadPoolExecutor(max_workers=len(lotes)) as executor:
        futures = {
            executor.submit(_worker_batch, lote, i + 1, callback_guardar): i
            for i, lote in enumerate(lotes)
        }
        for future in as_completed(futures):
            try:
                resultados.append(future.result())
            except Exception as err:
                logger.error(f"[PUBLINDEX-HOM-API] Worker falló: {err}")
                resultados.append({"guardadas": 0, "vacias": 0, "errores": 1})

    totales = {
        "guardadas": sum(r.get("guardadas", 0) for r in resultados),
        "vacias":    sum(r.get("vacias", 0) for r in resultados),
        "errores":   sum(r.get("errores", 0) for r in resultados),
    }
    logger.info(f"[PUBLINDEX-HOM-API] Finalizado — {totales}")
    return totales
