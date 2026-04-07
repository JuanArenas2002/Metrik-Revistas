from abc import ABC, abstractmethod
from typing import List, Optional
from ..entities.journal import Journal
from ..entities.metrics import Metrics

class JournalRepositoryPort(ABC):
    @abstractmethod
    def save(self, journal: Journal) -> Journal:
        pass

    @abstractmethod
    def find_by_id(self, journal_id: str) -> Optional[Journal]:
        pass

    @abstractmethod
    def find_by_issn(self, issn: str) -> Optional[Journal]:
        pass

    @abstractmethod
    def find_all(self, skip: int = 0, limit: int = 100) -> List[Journal]:
        pass

    @abstractmethod
    def update(self, journal: Journal) -> Journal:
        pass

    @abstractmethod
    def delete(self, journal_id: str) -> bool:
        pass

    @abstractmethod
    def save_metrics(self, metrics: Metrics) -> Metrics:
        pass

    @abstractmethod
    def find_metrics_by_journal(self, journal_id: str) -> List[Metrics]:
        pass

    @abstractmethod
    def find_duplicates(self) -> List[List[Journal]]:
        pass
