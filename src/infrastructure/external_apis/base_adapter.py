from abc import ABC
from ...domain.ports.external_api_port import ExternalAPIPort

class BaseExternalAPIAdapter(ExternalAPIPort, ABC):
    """Base class for external API adapters with common functionality."""

    def _normalize_issn(self, value: str) -> str:
        """Normalize ISSN to standard format XXXX-XXXX."""
        clean = value.replace("-", "").replace(" ", "")
        if len(clean) == 8:
            return f"{clean[:4]}-{clean[4:]}"
        return value
