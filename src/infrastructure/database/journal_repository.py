from typing import List, Optional
from sqlalchemy.orm import Session
from ...domain.entities.journal import Journal
from ...domain.entities.journal_identifier import JournalIdentifier
from ...domain.entities.metrics import Metrics
from ...domain.entities.category import Category
from ...domain.entities.publisher import Publisher
from ...domain.entities.open_access import OpenAccess
from ...domain.entities.ods import ODS
from ...domain.ports.journal_repository_port import JournalRepositoryPort
from .models import (
    JournalModel, JournalIdentifierModel, MetricsModel,
    CategoryModel, PublisherModel, OpenAccessModel, ODSModel, JournalODSModel
)
import uuid

class SQLAlchemyJournalRepository(JournalRepositoryPort):
    def __init__(self, db: Session):
        self._db = db

    def _to_domain(self, model: JournalModel) -> Journal:
        publisher = None
        if model.publisher:
            publisher = Publisher(
                id=model.publisher.id,
                name=model.publisher.name,
                country=model.publisher.country,
                email=model.publisher.email,
                website=model.publisher.website,
            )
        issns = [JournalIdentifier(value=i.value, issn_type=i.issn_type, journal_id=i.journal_id) for i in model.issns]
        categories = [Category(id=c.id, area=c.area, subarea=c.subarea, name=c.name, journal_id=c.journal_id) for c in model.categories]
        open_access = None
        if model.open_access:
            oa = model.open_access
            open_access = OpenAccess(
                id=oa.id, access_type=oa.access_type, license=oa.license,
                apc_cost=oa.apc_cost, apc_currency=oa.apc_currency, journal_id=oa.journal_id
            )
        ods_list = [
            ODS(id=a.ods.id, number=a.ods.number, name=a.ods.name, description=a.ods.description)
            for a in model.ods_associations if a.ods
        ]
        return Journal(
            id=model.id, title=model.title, abbreviated_title=model.abbreviated_title,
            email=model.email, publisher=publisher, issns=issns, categories=categories,
            open_access=open_access, ods_list=ods_list, peer_review_type=model.peer_review_type,
            country=model.country, language=model.language, created_at=model.created_at,
            updated_at=model.updated_at, is_active=model.is_active
        )

    def _get_or_create_publisher(self, publisher: Publisher) -> PublisherModel:
        pub_id = publisher.id
        pub = None
        if pub_id:
            pub = self._db.query(PublisherModel).filter_by(id=pub_id).first()
        if not pub:
            pub = PublisherModel(
                id=pub_id or str(uuid.uuid4()),
                name=publisher.name,
                country=publisher.country,
                email=publisher.email,
                website=publisher.website,
            )
            self._db.add(pub)
        return pub

    def _to_model(self, journal: Journal) -> JournalModel:
        model = JournalModel(
            id=journal.id, title=journal.title, abbreviated_title=journal.abbreviated_title,
            email=journal.email, peer_review_type=journal.peer_review_type,
            country=journal.country, language=journal.language,
            created_at=journal.created_at, updated_at=journal.updated_at,
            is_active=journal.is_active
        )
        if journal.publisher:
            pub = self._get_or_create_publisher(journal.publisher)
            model.publisher_id = pub.id
        for issn in journal.issns:
            model.issns.append(JournalIdentifierModel(
                id=str(uuid.uuid4()), value=issn.value, issn_type=issn.issn_type, journal_id=journal.id
            ))
        for cat in journal.categories:
            model.categories.append(CategoryModel(
                id=cat.id or str(uuid.uuid4()), area=cat.area, subarea=cat.subarea,
                name=cat.name, journal_id=journal.id
            ))
        if journal.open_access:
            oa = journal.open_access
            model.open_access = OpenAccessModel(
                id=oa.id or str(uuid.uuid4()), access_type=oa.access_type, license=oa.license,
                apc_cost=oa.apc_cost, apc_currency=oa.apc_currency, journal_id=journal.id
            )
        return model

    def save(self, journal: Journal) -> Journal:
        model = self._to_model(journal)
        self._db.add(model)
        self._db.commit()
        self._db.refresh(model)
        return self._to_domain(model)

    def find_by_id(self, journal_id: str) -> Optional[Journal]:
        model = self._db.query(JournalModel).filter_by(id=journal_id).first()
        return self._to_domain(model) if model else None

    def find_by_issn(self, issn: str) -> Optional[Journal]:
        identifier = self._db.query(JournalIdentifierModel).filter_by(value=issn).first()
        if not identifier:
            return None
        model = self._db.query(JournalModel).filter_by(id=identifier.journal_id).first()
        return self._to_domain(model) if model else None

    def find_all(self, skip: int = 0, limit: int = 100) -> List[Journal]:
        models = self._db.query(JournalModel).offset(skip).limit(limit).all()
        return [self._to_domain(m) for m in models]

    def update(self, journal: Journal) -> Journal:
        model = self._db.query(JournalModel).filter_by(id=journal.id).first()
        if not model:
            raise ValueError(f"Journal not found: {journal.id}")
        model.title = journal.title
        model.abbreviated_title = journal.abbreviated_title
        model.email = journal.email
        model.peer_review_type = journal.peer_review_type
        model.country = journal.country
        model.language = journal.language
        model.updated_at = journal.updated_at
        model.is_active = journal.is_active

        if journal.publisher:
            pub = self._get_or_create_publisher(journal.publisher)
            model.publisher_id = pub.id
        else:
            model.publisher_id = None

        # Update ISSNs - replace all
        for issn_model in list(model.issns):
            self._db.delete(issn_model)
        model.issns.clear()
        self._db.flush()
        for issn in journal.issns:
            model.issns.append(JournalIdentifierModel(
                id=str(uuid.uuid4()), value=issn.value, issn_type=issn.issn_type, journal_id=journal.id
            ))

        # Update categories - replace all
        for cat_model in list(model.categories):
            self._db.delete(cat_model)
        model.categories.clear()
        self._db.flush()
        for cat in journal.categories:
            model.categories.append(CategoryModel(
                id=cat.id or str(uuid.uuid4()), area=cat.area, subarea=cat.subarea,
                name=cat.name, journal_id=journal.id
            ))

        # Update open_access
        if journal.open_access:
            if model.open_access:
                model.open_access.access_type = journal.open_access.access_type
                model.open_access.license = journal.open_access.license
                model.open_access.apc_cost = journal.open_access.apc_cost
                model.open_access.apc_currency = journal.open_access.apc_currency
            else:
                oa = journal.open_access
                model.open_access = OpenAccessModel(
                    id=oa.id or str(uuid.uuid4()), access_type=oa.access_type, license=oa.license,
                    apc_cost=oa.apc_cost, apc_currency=oa.apc_currency, journal_id=journal.id
                )
        else:
            if model.open_access:
                self._db.delete(model.open_access)
                model.open_access = None

        self._db.commit()
        self._db.refresh(model)
        return self._to_domain(model)

    def delete(self, journal_id: str) -> bool:
        model = self._db.query(JournalModel).filter_by(id=journal_id).first()
        if not model:
            return False
        self._db.delete(model)
        self._db.commit()
        return True

    def save_metrics(self, metrics: Metrics) -> Metrics:
        model = MetricsModel(
            id=metrics.id, journal_id=metrics.journal_id, year=metrics.year,
            quartile=metrics.quartile, h_index=metrics.h_index, impact_factor=metrics.impact_factor,
            cite_score=metrics.cite_score, snip=metrics.snip, fwci=metrics.fwci,
            overton=metrics.overton, rni=metrics.rni, rii=metrics.rii,
            source=metrics.source, category_id=metrics.category_id, recorded_at=metrics.recorded_at
        )
        self._db.add(model)
        self._db.commit()
        self._db.refresh(model)
        metrics.id = model.id
        return metrics

    def find_metrics_by_journal(self, journal_id: str) -> List[Metrics]:
        models = self._db.query(MetricsModel).filter_by(journal_id=journal_id).all()
        return [Metrics(
            id=m.id, journal_id=m.journal_id, year=m.year, quartile=m.quartile,
            h_index=m.h_index, impact_factor=m.impact_factor, cite_score=m.cite_score,
            snip=m.snip, fwci=m.fwci, overton=m.overton, rni=m.rni, rii=m.rii,
            source=m.source, category_id=m.category_id, recorded_at=m.recorded_at
        ) for m in models]

    def find_duplicates(self) -> List[List[Journal]]:
        from sqlalchemy import func
        duplicate_issns = (
            self._db.query(JournalIdentifierModel.value)
            .group_by(JournalIdentifierModel.value)
            .having(func.count(JournalIdentifierModel.journal_id) > 1)
            .all()
        )
        result = []
        seen_ids = set()
        for (issn_val,) in duplicate_issns:
            identifiers = self._db.query(JournalIdentifierModel).filter_by(value=issn_val).all()
            group = []
            for identifier in identifiers:
                if identifier.journal_id not in seen_ids:
                    model = self._db.query(JournalModel).filter_by(id=identifier.journal_id).first()
                    if model:
                        group.append(self._to_domain(model))
                        seen_ids.add(identifier.journal_id)
            if len(group) > 1:
                result.append(group)
        return result
