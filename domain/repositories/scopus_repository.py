"""Puertos: persistencia de Scopus (API + Excel)."""
from abc import ABC, abstractmethod
from typing import List, Tuple


class ScopusRepository(ABC):
    @abstractmethod
    def save(self, journal: dict) -> dict:
        """Upsert revista Scopus (API)."""

    @abstractmethod
    def save_excel(self, journal: dict) -> bool:
        """Upsert revista del Excel Scopus Mar.2026."""

    @abstractmethod
    def save_coverage(self, source_id: str, coverage: str) -> bool:
        """Persiste rangos de cobertura parseando string 'YYYY-YYYY; YYYY'."""

    @abstractmethod
    def listar_issns_pendientes_latindex(self) -> List[Tuple[str, str]]:
        """Devuelve pares (issn, eissn) iberoamericanos sin entrada en Latindex."""
