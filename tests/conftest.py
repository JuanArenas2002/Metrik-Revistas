import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from src.infrastructure.database.models import Base
from src.infrastructure.database.journal_repository import SQLAlchemyJournalRepository
from src.application.services.journal_service import JournalService
from fastapi.testclient import TestClient
from src.interfaces.api.app import app
from src.infrastructure.database.config import get_db

@pytest.fixture(scope="function")
def db_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def journal_service(db_session):
    repo = SQLAlchemyJournalRepository(db_session)
    return JournalService(repo)

@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        yield db_session
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
