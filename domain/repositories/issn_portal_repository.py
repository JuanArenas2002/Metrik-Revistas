"""Puerto: persistencia ISSN Portal."""
from abc import ABC, abstractmethod
from typing import List


class IssnPortalRepository(ABC):
    @abstractmethod
    def save(self, journal: dict) -> bool:
        """Upsert revista en issn_portal_records (registra cambios automaticamente)."""

    @abstractmethod
    def save_fuente_cobertura(self, issn_busqueda: str, covered_by: list) -> bool:
        """Persiste fuentes de cobertura indexadas para ese ISSN."""

    @abstractmethod
    def listar_issns_sin_portal(self) -> List[str]:
        """ISSNs presentes en otras fuentes pero ausentes en issn_portal_records."""
