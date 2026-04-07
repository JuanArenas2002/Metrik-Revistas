from dataclasses import dataclass
from typing import List
from ...domain.ports.journal_repository_port import JournalRepositoryPort
from ...domain.ports.external_api_port import ExternalAPIPort
from ...domain.entities.journal import Journal
from ...infrastructure.logging.etl_logger import get_etl_logger
import uuid
from datetime import datetime, timezone

logger = get_etl_logger(__name__)

@dataclass
class SyncResult:
    source: str
    total_fetched: int
    created: int
    updated: int
    errors: int

class SyncJournalsUseCase:
    def __init__(self, repository: JournalRepositoryPort, api_adapter: ExternalAPIPort):
        self._repository = repository
        self._api = api_adapter

    def execute(self, query: str = "", max_results: int = 100) -> SyncResult:
        source = self._api.source_name
        logger.info(f"Syncing journals from {source}, query='{query}'")
        created = updated = errors = 0
        journals = []
        try:
            journals = self._api.fetch_journals(query, max_results)
        except Exception as e:
            logger.error(f"Failed to fetch from {source}: {e}")
            return SyncResult(source=source, total_fetched=0, created=0, updated=0, errors=1)

        for journal in journals:
            try:
                existing = None
                for issn_obj in journal.issns:
                    existing = self._repository.find_by_issn(issn_obj.value)
                    if existing:
                        break
                if existing:
                    journal.id = existing.id
                    journal.created_at = existing.created_at
                    journal.updated_at = datetime.now(timezone.utc)
                    self._repository.update(journal)
                    updated += 1
                else:
                    journal.id = str(uuid.uuid4())
                    journal.created_at = datetime.now(timezone.utc)
                    journal.updated_at = datetime.now(timezone.utc)
                    self._repository.save(journal)
                    created += 1
            except Exception as e:
                logger.error(f"Error processing journal '{journal.title}': {e}")
                errors += 1

        logger.info(f"Sync complete for {source}: created={created}, updated={updated}, errors={errors}")
        return SyncResult(source=source, total_fetched=len(journals), created=created, updated=updated, errors=errors)
