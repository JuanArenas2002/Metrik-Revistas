"""Puerto: persistencia de revistas OpenAlex."""
from abc import ABC, abstractmethod
from typing import Optional


class OpenAlexRepository(ABC):
    @abstractmethod
    def find_by_issn(self, issn: str) -> Optional[dict]:
        """Devuelve el registro OpenAlex que tenga ese ISSN o None."""

    @abstractmethod
    def find_by_id(self, record_id: int) -> Optional[dict]:
        """Devuelve el registro OpenAlex con ese id interno."""

    @abstractmethod
    def save(self, journal: dict) -> dict:
        """Upsert de revista OpenAlex. Devuelve el journal con su id interno."""
