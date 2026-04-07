from typing import List
from ...domain.entities.journal import Journal
from ...domain.ports.journal_repository_port import JournalRepositoryPort
from ...infrastructure.logging.etl_logger import get_etl_logger

logger = get_etl_logger(__name__)

class DeduplicateJournalsUseCase:
    def __init__(self, repository: JournalRepositoryPort):
        self._repository = repository

    def execute(self) -> List[List[Journal]]:
        """Find duplicate journals by ISSN and return groups of duplicates."""
        logger.info("Starting journal deduplication")
        duplicates = self._repository.find_duplicates()
        logger.info(f"Found {len(duplicates)} duplicate groups")
        return duplicates

    def merge(self, primary_id: str, duplicate_id: str) -> Journal:
        """Merge duplicate into primary journal."""
        primary = self._repository.find_by_id(primary_id)
        duplicate = self._repository.find_by_id(duplicate_id)
        if not primary or not duplicate:
            raise ValueError("Journal(s) not found")
        existing_issns = {i.value for i in primary.issns}
        for issn in duplicate.issns:
            if issn.value not in existing_issns:
                primary.issns.append(issn)
        existing_cats = {c.name for c in primary.categories}
        for cat in duplicate.categories:
            if cat.name not in existing_cats:
                primary.categories.append(cat)
        duplicate.is_active = False
        self._repository.update(duplicate)
        return self._repository.update(primary)
