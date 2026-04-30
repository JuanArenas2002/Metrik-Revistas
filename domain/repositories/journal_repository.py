from abc import ABC, abstractmethod
from typing import Optional


class JournalRepository(ABC):
    """Puerto: Contrato para persistencia de revistas"""

    @abstractmethod
    def find_openalex_by_issn(self, issn: str) -> Optional[dict]:
        """Buscar revista en openalex por ISSN"""
        pass

    @abstractmethod
    def save_openalex(self, journal: dict) -> dict:
        """Guardar o actualizar revista de openalex"""
        pass

    @abstractmethod
    def find_openalex_by_id(self, journal_id: int) -> Optional[dict]:
        """Buscar revista en openalex por ID"""
        pass