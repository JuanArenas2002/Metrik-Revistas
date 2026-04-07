from dataclasses import dataclass
from typing import Optional
from ...domain.entities.metrics import Metrics
from ...domain.ports.journal_repository_port import JournalRepositoryPort
from ...infrastructure.logging.etl_logger import get_etl_logger
import uuid
from datetime import datetime, timezone

logger = get_etl_logger(__name__)

@dataclass
class RegisterMetricsInput:
    journal_id: str
    year: int
    quartile: Optional[str] = None
    h_index: Optional[int] = None
    impact_factor: Optional[float] = None
    cite_score: Optional[float] = None
    snip: Optional[float] = None
    fwci: Optional[float] = None
    overton: Optional[float] = None
    rni: Optional[float] = None
    rii: Optional[float] = None
    source: Optional[str] = None
    category_id: Optional[str] = None

class RegisterMetricsUseCase:
    def __init__(self, repository: JournalRepositoryPort):
        self._repository = repository

    def execute(self, input_data: RegisterMetricsInput) -> Metrics:
        journal = self._repository.find_by_id(input_data.journal_id)
        if not journal:
            raise ValueError(f"Journal not found: {input_data.journal_id}")
        metrics = Metrics(
            id=str(uuid.uuid4()),
            journal_id=input_data.journal_id,
            year=input_data.year,
            quartile=input_data.quartile,
            h_index=input_data.h_index,
            impact_factor=input_data.impact_factor,
            cite_score=input_data.cite_score,
            snip=input_data.snip,
            fwci=input_data.fwci,
            overton=input_data.overton,
            rni=input_data.rni,
            rii=input_data.rii,
            source=input_data.source,
            category_id=input_data.category_id,
            recorded_at=datetime.now(timezone.utc),
        )
        saved = self._repository.save_metrics(metrics)
        logger.info(f"Metrics registered for journal {input_data.journal_id}, year {input_data.year}")
        return saved
