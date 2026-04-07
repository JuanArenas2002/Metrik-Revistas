from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ....infrastructure.database.config import get_db
from ....infrastructure.database.journal_repository import SQLAlchemyJournalRepository
from ....application.services.journal_service import JournalService
from ....application.use_cases.register_metrics import RegisterMetricsInput
from ..dto.metrics_dto import RegisterMetricsRequest, MetricsResponse

router = APIRouter(prefix="/metrics", tags=["metrics"])

def get_service(db: Session = Depends(get_db)) -> JournalService:
    repo = SQLAlchemyJournalRepository(db)
    return JournalService(repo)

@router.post("/", response_model=MetricsResponse, status_code=201)
def register_metrics(request: RegisterMetricsRequest, service: JournalService = Depends(get_service)):
    try:
        input_data = RegisterMetricsInput(
            journal_id=request.journal_id,
            year=request.year,
            quartile=request.quartile,
            h_index=request.h_index,
            impact_factor=request.impact_factor,
            cite_score=request.cite_score,
            snip=request.snip,
            fwci=request.fwci,
            overton=request.overton,
            rni=request.rni,
            rii=request.rii,
            source=request.source,
            category_id=request.category_id,
        )
        metrics = service.register_metrics(input_data)
        return MetricsResponse(
            id=metrics.id, journal_id=metrics.journal_id, year=metrics.year,
            quartile=metrics.quartile, h_index=metrics.h_index, impact_factor=metrics.impact_factor,
            cite_score=metrics.cite_score, snip=metrics.snip, fwci=metrics.fwci,
            overton=metrics.overton, rni=metrics.rni, rii=metrics.rii,
            source=metrics.source, category_id=metrics.category_id, recorded_at=metrics.recorded_at
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
