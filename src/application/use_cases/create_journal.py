from dataclasses import dataclass
from typing import Optional
from ...domain.entities.journal import Journal
from ...domain.ports.journal_repository_port import JournalRepositoryPort
from ...infrastructure.logging.etl_logger import get_etl_logger
import uuid
from datetime import datetime, timezone

logger = get_etl_logger(__name__)

@dataclass
class CreateJournalInput:
    title: str
    abbreviated_title: Optional[str] = None
    email: Optional[str] = None
    peer_review_type: Optional[str] = None
    country: Optional[str] = None
    language: Optional[str] = None

@dataclass
class CreateJournalOutput:
    journal: Journal
    created: bool

class CreateJournalUseCase:
    def __init__(self, repository: JournalRepositoryPort):
        self._repository = repository

    def execute(self, input_data: CreateJournalInput) -> CreateJournalOutput:
        logger.info(f"Creating journal: {input_data.title}")
        journal = Journal(
            id=str(uuid.uuid4()),
            title=input_data.title,
            abbreviated_title=input_data.abbreviated_title,
            email=input_data.email,
            peer_review_type=input_data.peer_review_type,
            country=input_data.country,
            language=input_data.language,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        saved = self._repository.save(journal)
        logger.info(f"Journal created with ID: {saved.id}")
        return CreateJournalOutput(journal=saved, created=True)
