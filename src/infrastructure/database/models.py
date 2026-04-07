from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship, DeclarativeBase
from datetime import datetime, timezone

def _now():
    return datetime.now(timezone.utc)

class Base(DeclarativeBase):
    pass

class PublisherModel(Base):
    __tablename__ = "publishers"
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    country = Column(String, nullable=True)
    email = Column(String, nullable=True)
    website = Column(String, nullable=True)
    journals = relationship("JournalModel", back_populates="publisher")

class JournalModel(Base):
    __tablename__ = "journals"
    id = Column(String, primary_key=True)
    title = Column(String, nullable=False)
    abbreviated_title = Column(String, nullable=True)
    email = Column(String, nullable=True)
    publisher_id = Column(String, ForeignKey("publishers.id"), nullable=True)
    peer_review_type = Column(String, nullable=True)
    country = Column(String, nullable=True)
    language = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=_now)
    updated_at = Column(DateTime, default=_now, onupdate=_now)

    publisher = relationship("PublisherModel", back_populates="journals")
    issns = relationship("JournalIdentifierModel", back_populates="journal", cascade="all, delete-orphan")
    categories = relationship("CategoryModel", back_populates="journal", cascade="all, delete-orphan")
    open_access = relationship("OpenAccessModel", back_populates="journal", uselist=False, cascade="all, delete-orphan")
    ods_associations = relationship("JournalODSModel", back_populates="journal", cascade="all, delete-orphan")
    metrics = relationship("MetricsModel", back_populates="journal", cascade="all, delete-orphan")

class JournalIdentifierModel(Base):
    __tablename__ = "journal_identifiers"
    id = Column(String, primary_key=True)
    value = Column(String, nullable=False)
    issn_type = Column(String, nullable=False)
    journal_id = Column(String, ForeignKey("journals.id"), nullable=False)
    journal = relationship("JournalModel", back_populates="issns")

class CategoryModel(Base):
    __tablename__ = "categories"
    id = Column(String, primary_key=True)
    area = Column(String, nullable=True)
    subarea = Column(String, nullable=True)
    name = Column(String, nullable=False)
    journal_id = Column(String, ForeignKey("journals.id"), nullable=False)
    journal = relationship("JournalModel", back_populates="categories")

class OpenAccessModel(Base):
    __tablename__ = "open_access"
    id = Column(String, primary_key=True)
    access_type = Column(String, nullable=False)
    license = Column(String, nullable=True)
    apc_cost = Column(Float, nullable=True)
    apc_currency = Column(String, nullable=True)
    journal_id = Column(String, ForeignKey("journals.id"), nullable=False)
    journal = relationship("JournalModel", back_populates="open_access")

class ODSModel(Base):
    __tablename__ = "ods"
    id = Column(Integer, primary_key=True, autoincrement=True)
    number = Column(Integer, nullable=False, unique=True)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    journal_associations = relationship("JournalODSModel", back_populates="ods")

class JournalODSModel(Base):
    __tablename__ = "journal_ods"
    journal_id = Column(String, ForeignKey("journals.id"), primary_key=True)
    ods_id = Column(Integer, ForeignKey("ods.id"), primary_key=True)
    journal = relationship("JournalModel", back_populates="ods_associations")
    ods = relationship("ODSModel", back_populates="journal_associations")

class MetricsModel(Base):
    __tablename__ = "metrics"
    id = Column(String, primary_key=True)
    journal_id = Column(String, ForeignKey("journals.id"), nullable=False)
    year = Column(Integer, nullable=True)
    quartile = Column(String, nullable=True)
    h_index = Column(Integer, nullable=True)
    impact_factor = Column(Float, nullable=True)
    cite_score = Column(Float, nullable=True)
    snip = Column(Float, nullable=True)
    fwci = Column(Float, nullable=True)
    overton = Column(Float, nullable=True)
    rni = Column(Float, nullable=True)
    rii = Column(Float, nullable=True)
    source = Column(String, nullable=True)
    category_id = Column(String, nullable=True)
    recorded_at = Column(DateTime, default=_now)
    journal = relationship("JournalModel", back_populates="metrics")
