"""Puerto: persistencia Latindex."""
from abc import ABC, abstractmethod


class LatindexRepository(ABC):
    @abstractmethod
    def save(self, journal: dict) -> bool:
        """Upsert revista en latindex_records."""
