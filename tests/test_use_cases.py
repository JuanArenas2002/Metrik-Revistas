import pytest
from src.application.use_cases.create_journal import CreateJournalUseCase, CreateJournalInput
from src.application.use_cases.register_metrics import RegisterMetricsUseCase, RegisterMetricsInput

def test_create_journal(journal_service):
    input_data = CreateJournalInput(title="Journal of Testing", country="US", language="English")
    journal = journal_service.create_journal(input_data)
    assert journal.id is not None
    assert journal.title == "Journal of Testing"

def test_register_metrics(journal_service):
    journal = journal_service.create_journal(CreateJournalInput(title="Journal A"))
    metrics_input = RegisterMetricsInput(
        journal_id=journal.id, year=2023, quartile="Q2",
        impact_factor=3.5, cite_score=4.2
    )
    metrics = journal_service.register_metrics(metrics_input)
    assert metrics.id is not None
    assert metrics.quartile == "Q2"
    assert metrics.impact_factor == 3.5

def test_register_metrics_journal_not_found(journal_service):
    with pytest.raises(ValueError, match="Journal not found"):
        journal_service.register_metrics(RegisterMetricsInput(
            journal_id="nonexistent", year=2023
        ))

def test_get_all_journals(journal_service):
    journal_service.create_journal(CreateJournalInput(title="Journal 1"))
    journal_service.create_journal(CreateJournalInput(title="Journal 2"))
    journals = journal_service.get_all_journals()
    assert len(journals) >= 2

def test_deduplicate_no_duplicates(journal_service):
    journal_service.create_journal(CreateJournalInput(title="Unique Journal A"))
    result = journal_service.deduplicate()
    assert isinstance(result, list)
