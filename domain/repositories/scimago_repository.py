"""Puerto: persistencia de SCImago (records + anuales)."""
from abc import ABC, abstractmethod


class ScimagoRepository(ABC):
    @abstractmethod
    def save(self, journal: dict) -> dict:
        """Upsert revista SCImago en scimago_records."""

    @abstractmethod
    def save_anual(self, journal: dict) -> bool:
        """Upsert metricas anuales en scimago_anual."""
