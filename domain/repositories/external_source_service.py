from abc import ABC, abstractmethod
from typing import List


class ExternalSourceService(ABC):
    """Puerto: Contrato para integración con fuentes externas"""

    @abstractmethod
    def fetch_journals(self, query: str, limit: int = 100) -> List[dict]:
        """Extraer revistas de API externa"""
        pass

    @abstractmethod
    def fetch_metrics(self, journal_id: str) -> dict:
        """Extraer métricas de API externa"""
        pass