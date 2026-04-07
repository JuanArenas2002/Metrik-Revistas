from dataclasses import dataclass, field
from typing import List
from ...domain.ports.external_api_port import ExternalAPIPort
from ...domain.ports.journal_repository_port import JournalRepositoryPort
from ...application.use_cases.sync_journals import SyncJournalsUseCase, SyncResult
from ...infrastructure.logging.etl_logger import get_etl_logger

logger = get_etl_logger(__name__)

@dataclass
class ETLPipelineResult:
    sources_processed: int = 0
    total_fetched: int = 0
    total_created: int = 0
    total_updated: int = 0
    total_errors: int = 0
    results: List[SyncResult] = field(default_factory=list)

class ETLPipeline:
    def __init__(self, repository: JournalRepositoryPort, api_adapters: List[ExternalAPIPort]):
        self._repository = repository
        self._adapters = api_adapters

    def run(self, query: str = "", max_results: int = 100) -> ETLPipelineResult:
        logger.info(f"Starting ETL pipeline with {len(self._adapters)} source(s)")
        result = ETLPipelineResult()

        for adapter in self._adapters:
            logger.info(f"Processing source: {adapter.source_name}")
            sync_uc = SyncJournalsUseCase(self._repository, adapter)
            try:
                sync_result = sync_uc.execute(query, max_results)
                result.results.append(sync_result)
                result.sources_processed += 1
                result.total_fetched += sync_result.total_fetched
                result.total_created += sync_result.created
                result.total_updated += sync_result.updated
                result.total_errors += sync_result.errors
                logger.info(f"Source {adapter.source_name} done: fetched={sync_result.total_fetched}")
            except Exception as e:
                logger.error(f"Pipeline error for {adapter.source_name}: {e}")
                result.total_errors += 1

        logger.info(f"ETL pipeline complete: created={result.total_created}, updated={result.total_updated}, errors={result.total_errors}")
        return result
