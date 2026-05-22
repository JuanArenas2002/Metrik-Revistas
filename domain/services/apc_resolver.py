"""Servicio de dominio: resuelve APC consolidado priorizando OpenAlex sobre DOAJ."""
import logging
import re
from typing import Optional

from domain.entities import APC

logger = logging.getLogger(__name__)


class ApcResolver:
    """Aplica regla de negocio: OpenAlex tiene prioridad, DOAJ es fallback."""

    @staticmethod
    def resolver(apc_openalex_usd: Optional[int], apc_doaj_texto: Optional[str]) -> APC:
        if apc_openalex_usd is not None:
            return APC(valor_usd=int(apc_openalex_usd), fuente="OpenAlex")

        if not apc_doaj_texto:
            return APC(valor_usd=None, fuente=None)

        try:
            from forex_python.converter import CurrencyRates  # type: ignore
        except ImportError:
            logger.warning("forex_python no disponible, devolviendo APC DOAJ sin convertir")
            return APC(valor_usd=None, fuente="DOAJ")

        try:
            match = re.search(r"(\d+(?:\.\d+)?)\s*([A-Z]{3})", apc_doaj_texto.strip())
            if not match:
                return APC(valor_usd=None, fuente="DOAJ")
            valor = float(match.group(1))
            moneda = match.group(2)
            if moneda == "USD":
                return APC(valor_usd=int(valor), fuente="DOAJ")
            rates = CurrencyRates()
            return APC(valor_usd=int(rates.convert(moneda, "USD", valor)), fuente="DOAJ")
        except Exception as err:
            logger.error(f"error convirtiendo APC DOAJ '{apc_doaj_texto}': {err}")
            return APC(valor_usd=None, fuente="DOAJ")
