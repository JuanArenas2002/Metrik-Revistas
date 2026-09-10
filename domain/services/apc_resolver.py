"""Servicio de dominio: resuelve APC consolidado priorizando OpenAlex sobre DOAJ."""
import re
from typing import Optional

from domain.entities import APC


class ApcResolver:
    """Aplica regla de negocio: OpenAlex tiene prioridad, DOAJ es fallback."""

    @staticmethod
    def resolver(apc_openalex_usd: Optional[int], apc_doaj_texto: Optional[str]) -> APC:
        if apc_openalex_usd is not None:
            return APC(valor_usd=int(apc_openalex_usd), fuente="OpenAlex")

        if not apc_doaj_texto:
            return APC(valor_usd=None, fuente=None)

        # ponytail: DOAJ suele listar varias monedas ("1590 EUR; 1890 USD; 1240
        # GBP"); se usa la cifra en USD si esta presente y si no, no se convierte.
        # Antes llamaba forex_python.CurrencyRates().convert() en cada request:
        # una llamada HTTP en vivo, sin cache ni timeout, a un servicio ya
        # conocido por caerse -> esa espera colgaba el endpoint (504 en
        # produccion). Si algun dia se necesita conversion real, cachear/batch
        # las tasas en el ETL en vez de pegarle a una API externa por request.
        match = re.search(r"(\d+(?:\.\d+)?)\s*USD", apc_doaj_texto)
        if match:
            return APC(valor_usd=int(float(match.group(1))), fuente="DOAJ")
        return APC(valor_usd=None, fuente="DOAJ")
