from typing import List, Optional
from ...domain.entities.journal import Journal
from ...domain.entities.journal_identifier import JournalIdentifier
from ...domain.entities.category import Category
from ...domain.entities.publisher import Publisher
from .base_adapter import BaseExternalAPIAdapter
from ..logging.etl_logger import get_etl_logger

logger = get_etl_logger(__name__)

class ScieloAdapter(BaseExternalAPIAdapter):
    @property
    def source_name(self) -> str:
        return "scielo"

    def fetch_journals(self, query: str = "", max_results: int = 100) -> List[Journal]:
        logger.info(f"[MOCK] SciELO: fetching journals with query='{query}'")
        return [
            Journal(
                title="Revista Brasileira de Bot\u00e2nica",
                abbreviated_title="Rev. Bras. Bot.",
                issns=[JournalIdentifier(value="0100-8404", issn_type="ISSN"), JournalIdentifier(value="1806-9959", issn_type="E-ISSN")],
                publisher=Publisher(name="Springer", country="Brazil"),
                categories=[Category(name="Botany", area="Life Sciences")],
                country="Brazil", language="Portuguese"
            ),
        ]

    def fetch_journal_by_issn(self, issn: str) -> Optional[Journal]:
        logger.info(f"[MOCK] SciELO: fetching journal by ISSN={issn}")
        return None
