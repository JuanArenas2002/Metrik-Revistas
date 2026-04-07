from abc import ABC, abstractmethod
from typing import List, Optional
from ..entities.journal import Journal

class ExternalAPIPort(ABC):
    @abstractmethod
    def fetch_journals(self, query: str, max_results: int = 100) -> List[Journal]:
        pass

    @abstractmethod
    def fetch_journal_by_issn(self, issn: str) -> Optional[Journal]:
        pass

    @property
    @abstractmethod
    def source_name(self) -> str:
        pass
