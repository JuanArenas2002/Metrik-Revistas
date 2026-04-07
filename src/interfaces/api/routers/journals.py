from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List

from ....infrastructure.database.config import get_db
from ....infrastructure.database.journal_repository import SQLAlchemyJournalRepository
from ....application.services.journal_service import JournalService
from ....application.use_cases.create_journal import CreateJournalInput
from ....application.use_cases.update_journal import UpdateJournalInput
from ....domain.entities.journal_identifier import JournalIdentifier as JournalIdentifierEntity
from ....domain.entities.category import Category as CategoryEntity
from ....domain.entities.publisher import Publisher as PublisherEntity
from ....domain.entities.open_access import OpenAccess as OpenAccessEntity
from ....domain.entities.ods import ODS as ODSEntity
from ..dto.journal_dto import (
    CreateJournalRequest, JournalResponse, JournalIdentifierDTO,
    PublisherDTO, CategoryDTO, OpenAccessDTO, ODSDTO
)

router = APIRouter(prefix="/journals", tags=["journals"])

def get_service(db: Session = Depends(get_db)) -> JournalService:
    repo = SQLAlchemyJournalRepository(db)
    return JournalService(repo)

def journal_to_response(journal) -> JournalResponse:
    return JournalResponse(
        id=journal.id,
        title=journal.title,
        abbreviated_title=journal.abbreviated_title,
        email=journal.email,
        peer_review_type=journal.peer_review_type,
        country=journal.country,
        language=journal.language,
        issns=[JournalIdentifierDTO(value=i.value, issn_type=i.issn_type) for i in journal.issns],
        publisher=PublisherDTO(
            id=journal.publisher.id, name=journal.publisher.name,
            country=journal.publisher.country, email=journal.publisher.email,
            website=journal.publisher.website
        ) if journal.publisher else None,
        categories=[CategoryDTO(id=c.id, area=c.area, subarea=c.subarea, name=c.name) for c in journal.categories],
        open_access=OpenAccessDTO(
            id=journal.open_access.id, access_type=journal.open_access.access_type,
            license=journal.open_access.license, apc_cost=journal.open_access.apc_cost,
            apc_currency=journal.open_access.apc_currency
        ) if journal.open_access else None,
        ods_list=[ODSDTO(id=o.id, number=o.number, name=o.name, description=o.description) for o in journal.ods_list],
        is_active=journal.is_active,
        created_at=journal.created_at,
        updated_at=journal.updated_at,
    )

@router.get("/", response_model=List[JournalResponse])
def list_journals(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    service: JournalService = Depends(get_service)
):
    journals = service.get_all_journals(skip=skip, limit=limit)
    return [journal_to_response(j) for j in journals]

@router.get("/{journal_id}", response_model=JournalResponse)
def get_journal(journal_id: str, service: JournalService = Depends(get_service)):
    journal = service.get_journal(journal_id)
    if not journal:
        raise HTTPException(status_code=404, detail="Journal not found")
    return journal_to_response(journal)

@router.post("/", response_model=JournalResponse, status_code=201)
def create_journal(request: CreateJournalRequest, service: JournalService = Depends(get_service)):
    input_data = CreateJournalInput(
        title=request.title,
        abbreviated_title=request.abbreviated_title,
        email=request.email,
        peer_review_type=request.peer_review_type,
        country=request.country,
        language=request.language,
    )
    journal = service.create_journal(input_data)
    if any([request.issns, request.publisher, request.categories, request.open_access, request.ods_list]):
        update_input = UpdateJournalInput(
            journal_id=journal.id,
            issns=[JournalIdentifierEntity(value=i.value, issn_type=i.issn_type) for i in (request.issns or [])],
            publisher=PublisherEntity(
                id=request.publisher.id, name=request.publisher.name,
                country=request.publisher.country, email=request.publisher.email,
                website=request.publisher.website
            ) if request.publisher else None,
            categories=[CategoryEntity(area=c.area, subarea=c.subarea, name=c.name) for c in (request.categories or [])],
            open_access=OpenAccessEntity(
                access_type=request.open_access.access_type, license=request.open_access.license,
                apc_cost=request.open_access.apc_cost, apc_currency=request.open_access.apc_currency
            ) if request.open_access else None,
            ods_list=[ODSEntity(number=o.number, name=o.name, description=o.description) for o in (request.ods_list or [])],
        )
        journal = service.update_journal(update_input) or journal
    return journal_to_response(journal)

@router.get("/{journal_id}/metrics", response_model=List[dict])
def get_journal_metrics(journal_id: str, service: JournalService = Depends(get_service)):
    journal = service.get_journal(journal_id)
    if not journal:
        raise HTTPException(status_code=404, detail="Journal not found")
    metrics = service.get_metrics(journal_id)
    return [
        {
            "id": m.id, "year": m.year, "quartile": m.quartile,
            "impact_factor": m.impact_factor, "cite_score": m.cite_score,
            "h_index": m.h_index, "snip": m.snip, "fwci": m.fwci
        }
        for m in metrics
    ]
