from typing import List, Optional
from ...domain.entities.journal import Journal
from ...domain.entities.journal_identifier import JournalIdentifier
from ...domain.entities.category import Category
from ...domain.entities.open_access import OpenAccess
from ...domain.entities.publisher import Publisher
from .base_adapter import BaseExternalAPIAdapter
from ..logging.etl_logger import get_etl_logger

logger = get_etl_logger(__name__)

class DOAJAdapter(BaseExternalAPIAdapter):
    @property
    def source_name(self) -> str:
        return "doaj"

    def fetch_journals(self, query: str = "", max_results: int = 100) -> List[Journal]:
        logger.info(f"[MOCK] DOAJ: fetching journals with query='{query}'")
        return [
            Journal(
                title="PeerJ",
                abbreviated_title="PeerJ",
                issns=[JournalIdentifier(value="2167-8359", issn_type="E-ISSN")],
                publisher=Publisher(name="PeerJ Inc.", country="US"),
                categories=[Category(name="General Medicine", area="Medicine")],
                open_access=OpenAccess(access_type="gold", license="CC BY"),
                country="US", language="English"
            ),
        ]

    def fetch_journal_by_issn(self, issn: str) -> Optional[Journal]:
        logger.info(f"[MOCK] DOAJ: fetching journal by ISSN={issn}")
        return None
