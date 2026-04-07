from typing import List, Optional
from ...domain.entities.journal import Journal
from ...domain.entities.metrics import Metrics
from ...domain.ports.journal_repository_port import JournalRepositoryPort
from ...domain.ports.external_api_port import ExternalAPIPort
from ..use_cases.create_journal import CreateJournalUseCase, CreateJournalInput
from ..use_cases.update_journal import UpdateJournalUseCase, UpdateJournalInput
from ..use_cases.register_metrics import RegisterMetricsUseCase, RegisterMetricsInput
from ..use_cases.deduplicate_journals import DeduplicateJournalsUseCase
from ..use_cases.sync_journals import SyncJournalsUseCase, SyncResult

class JournalService:
    def __init__(self, repository: JournalRepositoryPort):
        self._repository = repository
        self._create_uc = CreateJournalUseCase(repository)
        self._update_uc = UpdateJournalUseCase(repository)
        self._metrics_uc = RegisterMetricsUseCase(repository)
        self._dedup_uc = DeduplicateJournalsUseCase(repository)

    def create_journal(self, input_data: CreateJournalInput) -> Journal:
        return self._create_uc.execute(input_data).journal

    def update_journal(self, input_data: UpdateJournalInput) -> Optional[Journal]:
        return self._update_uc.execute(input_data)

    def get_journal(self, journal_id: str) -> Optional[Journal]:
        return self._repository.find_by_id(journal_id)

    def get_all_journals(self, skip: int = 0, limit: int = 100) -> List[Journal]:
        return self._repository.find_all(skip=skip, limit=limit)

    def register_metrics(self, input_data: RegisterMetricsInput) -> Metrics:
        return self._metrics_uc.execute(input_data)

    def get_metrics(self, journal_id: str) -> List[Metrics]:
        return self._repository.find_metrics_by_journal(journal_id)

    def deduplicate(self) -> List[List[Journal]]:
        return self._dedup_uc.execute()

    def sync_from_source(self, api_adapter: ExternalAPIPort, query: str = "", max_results: int = 100) -> SyncResult:
        sync_uc = SyncJournalsUseCase(self._repository, api_adapter)
        return sync_uc.execute(query, max_results)
