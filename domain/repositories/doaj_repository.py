"""Puerto: persistencia DOAJ."""
from abc import ABC, abstractmethod


class DoajRepository(ABC):
    @abstractmethod
    def save(self, journal: dict) -> bool:
        """Upsert revista en doaj_records."""
