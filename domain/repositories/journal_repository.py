from abc import ABC, abstractmethod
from typing import Optional


class JournalRepository(ABC):
    """Puerto: Contrato para persistencia de revistas"""

    @abstractmethod
    def find_by_issn(self, issn: str) -> Optional[dict]:
        """Buscar revista por ISSN"""
        pass

    @abstractmethod
    def save(self, journal: dict) -> dict:
        """Guardar o actualizar revista"""
        pass

    @abstractmethod
    def find_by_id(self, journal_id: int) -> Optional[dict]:
        """Buscar revista por ID"""
        pass