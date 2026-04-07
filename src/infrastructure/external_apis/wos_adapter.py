from typing import List, Optional
from ...domain.entities.journal import Journal
from ...domain.entities.journal_identifier import JournalIdentifier
from ...domain.entities.category import Category
from ...domain.entities.publisher import Publisher
from .base_adapter import BaseExternalAPIAdapter
from ..logging.etl_logger import get_etl_logger

logger = get_etl_logger(__name__)

class WoSAdapter(BaseExternalAPIAdapter):
    @property
    def source_name(self) -> str:
        return "web_of_science"

    def fetch_journals(self, query: str = "", max_results: int = 100) -> List[Journal]:
        logger.info(f"[MOCK] WoS: fetching journals with query='{query}'")
        return [
            Journal(
                title="Cell",
                abbreviated_title="Cell",
                issns=[JournalIdentifier(value="0092-8674", issn_type="ISSN")],
                publisher=Publisher(name="Elsevier", country="Netherlands"),
                categories=[Category(name="Cell Biology", area="Life Sciences")],
                country="US", language="English"
            ),
        ]

    def fetch_journal_by_issn(self, issn: str) -> Optional[Journal]:
        logger.info(f"[MOCK] WoS: fetching journal by ISSN={issn}")
        return None
