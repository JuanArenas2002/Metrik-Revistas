import pytest
from src.domain.entities.journal import Journal
from src.domain.entities.journal_identifier import JournalIdentifier
from src.domain.entities.metrics import Metrics
from src.domain.entities.category import Category
from src.domain.entities.publisher import Publisher
from src.domain.entities.open_access import OpenAccess
from src.domain.entities.ods import ODS
from src.domain.value_objects.issn import ISSN

def test_journal_creation():
    journal = Journal(title="Test Journal", id="1")
    assert journal.title == "Test Journal"
    assert journal.is_active is True

def test_journal_get_issn():
    journal = Journal(
        title="Test",
        issns=[
            JournalIdentifier(value="1234-5678", issn_type="ISSN"),
            JournalIdentifier(value="8765-4321", issn_type="E-ISSN"),
        ]
    )
    assert journal.get_issn() == "1234-5678"
    assert journal.get_eissn() == "8765-4321"
    assert journal.get_print_issn() is None

def test_issn_value_object_valid():
    issn = ISSN("1234-5678")
    assert str(issn) == "1234-5678"

def test_issn_value_object_valid_x():
    issn = ISSN("1234-567X")
    assert str(issn) == "1234-567X"

def test_issn_value_object_invalid():
    with pytest.raises(ValueError):
        ISSN("invalid")

def test_metrics_creation():
    m = Metrics(journal_id="j1", year=2023, quartile="Q1", impact_factor=5.0)
    assert m.quartile == "Q1"
    assert m.impact_factor == 5.0

def test_category_creation():
    cat = Category(name="Computer Science", area="Technology")
    assert cat.name == "Computer Science"

def test_ods_creation():
    ods = ODS(number=4, name="Quality Education")
    assert ods.number == 4

def test_open_access_creation():
    oa = OpenAccess(access_type="gold", license="CC BY")
    assert oa.access_type == "gold"
