"""Servicio de dominio: resuelve APC consolidado priorizando OpenAlex sobre DOAJ."""
import logging
import re
import time
from typing import Optional

import requests

from domain.entities import APC

logger = logging.getLogger(__name__)

# ponytail: cache de tasas en memoria de proceso (se pierde al reiniciar).
# Evita pegarle a la API de cambio en cada request: la causa original del 504
# era exactamente eso (una llamada en vivo, sin cache ni timeout, por request).
# Si se necesita compartir entre workers, pasar a una tabla/Redis.
_RATE_CACHE: dict = {}
_TTL_OK = 12 * 3600   # tasa obtenida: valida 12h
_TTL_FAIL = 600       # fallo/timeout: no reintentar antes de 10 min


def _tasa_a_usd(moneda: str) -> Optional[float]:
    cached = _RATE_CACHE.get(moneda)
    if cached:
        tasa, ts = cached
        ttl = _TTL_OK if tasa is not None else _TTL_FAIL
        if time.monotonic() - ts < ttl:
            return tasa

    tasa = None
    try:
        res = requests.get(
            "https://api.frankfurter.app/latest",
            params={"from": moneda, "to": "USD"},
            timeout=3,
        )
        res.raise_for_status()
        tasa = res.json()["rates"]["USD"]
    except Exception as err:
        logger.warning(f"no se pudo obtener tasa {moneda}->USD: {err}")

    _RATE_CACHE[moneda] = (tasa, time.monotonic())
    return tasa


class ApcResolver:
    """Aplica regla de negocio: OpenAlex tiene prioridad, DOAJ es fallback."""

    @staticmethod
    def resolver(apc_openalex_usd: Optional[int], apc_doaj_texto: Optional[str]) -> APC:
        if apc_openalex_usd is not None:
            return APC(valor_usd=int(apc_openalex_usd), fuente="OpenAlex")

        if not apc_doaj_texto:
            return APC(valor_usd=None, fuente=None)

        # DOAJ suele listar varias monedas ("1590 EUR; 1890 USD; 1240 GBP");
        # si ya trae USD se usa esa cifra directo, sin llamar a nada.
        matches = re.findall(r"(\d+(?:\.\d+)?)\s*([A-Z]{3})", apc_doaj_texto)
        if not matches:
            return APC(valor_usd=None, fuente="DOAJ")

        usd = next((v for v, moneda in matches if moneda == "USD"), None)
        if usd is not None:
            return APC(valor_usd=int(float(usd)), fuente="DOAJ")

        valor, moneda = matches[0]
        tasa = _tasa_a_usd(moneda)
        if tasa is None:
            return APC(valor_usd=None, fuente="DOAJ")
        return APC(valor_usd=int(float(valor) * tasa), fuente="DOAJ")
