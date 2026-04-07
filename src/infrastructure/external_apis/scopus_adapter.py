from typing import List, Optional
from ...domain.entities.journal import Journal
from ...domain.entities.journal_identifier import JournalIdentifier
from ...domain.entities.category import Category
from ...domain.entities.publisher import Publisher
from .base_adapter import BaseExternalAPIAdapter
from ..logging.etl_logger import get_etl_logger

logger = get_etl_logger(__name__)

class ScopusAdapter(BaseExternalAPIAdapter):
    @property
    def source_name(self) -> str:
        return "scopus"

    def fetch_journals(self, query: str = "", max_results: int = 100) -> List[Journal]:
        logger.info(f"[MOCK] Scopus: fetching journals with query='{query}'")
        return [
            Journal(
                title="Nature",
                abbreviated_title="Nature",
                issns=[JournalIdentifier(value="0028-0836", issn_type="ISSN"), JournalIdentifier(value="1476-4687", issn_type="E-ISSN")],
                publisher=Publisher(name="Springer Nature", country="UK"),
                categories=[Category(name="Multidisciplinary Sciences", area="Natural Sciences")],
                country="UK", language="English"
            ),
            Journal(
                title="Science",
                abbreviated_title="Science",
                issns=[JournalIdentifier(value="0036-8075", issn_type="ISSN"), JournalIdentifier(value="1095-9203", issn_type="E-ISSN")],
                publisher=Publisher(name="American Association for the Advancement of Science", country="US"),
                categories=[Category(name="Multidisciplinary Sciences", area="Natural Sciences")],
                country="US", language="English"
            ),
        ]

    def fetch_journal_by_issn(self, issn: str) -> Optional[Journal]:
        logger.info(f"[MOCK] Scopus: fetching journal by ISSN={issn}")
        return None
