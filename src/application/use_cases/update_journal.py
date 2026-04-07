from dataclasses import dataclass, field
from typing import Optional, List
from ...domain.entities.journal import Journal
from ...domain.entities.journal_identifier import JournalIdentifier
from ...domain.entities.category import Category
from ...domain.entities.publisher import Publisher
from ...domain.entities.open_access import OpenAccess
from ...domain.entities.ods import ODS
from ...domain.ports.journal_repository_port import JournalRepositoryPort
from ...infrastructure.logging.etl_logger import get_etl_logger
from datetime import datetime, timezone

logger = get_etl_logger(__name__)

@dataclass
class UpdateJournalInput:
    journal_id: str
    title: Optional[str] = None
    abbreviated_title: Optional[str] = None
    email: Optional[str] = None
    peer_review_type: Optional[str] = None
    country: Optional[str] = None
    language: Optional[str] = None
    issns: Optional[List[JournalIdentifier]] = None
    categories: Optional[List[Category]] = None
    publisher: Optional[Publisher] = None
    open_access: Optional[OpenAccess] = None
    ods_list: Optional[List[ODS]] = None

class UpdateJournalUseCase:
    def __init__(self, repository: JournalRepositoryPort):
        self._repository = repository

    def execute(self, input_data: UpdateJournalInput) -> Optional[Journal]:
        journal = self._repository.find_by_id(input_data.journal_id)
        if not journal:
            logger.warning(f"Journal not found: {input_data.journal_id}")
            return None
        if input_data.title is not None:
            journal.title = input_data.title
        if input_data.abbreviated_title is not None:
            journal.abbreviated_title = input_data.abbreviated_title
        if input_data.email is not None:
            journal.email = input_data.email
        if input_data.peer_review_type is not None:
            journal.peer_review_type = input_data.peer_review_type
        if input_data.country is not None:
            journal.country = input_data.country
        if input_data.language is not None:
            journal.language = input_data.language
        if input_data.issns is not None:
            journal.issns = input_data.issns
        if input_data.categories is not None:
            journal.categories = input_data.categories
        if input_data.publisher is not None:
            journal.publisher = input_data.publisher
        if input_data.open_access is not None:
            journal.open_access = input_data.open_access
        if input_data.ods_list is not None:
            journal.ods_list = input_data.ods_list
        journal.updated_at = datetime.now(timezone.utc)
        updated = self._repository.update(journal)
        logger.info(f"Journal updated: {updated.id}")
        return updated
