import pytest

def test_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["message"] == "Metrik Revistas API"

def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_list_journals_empty(client):
    response = client.get("/journals/")
    assert response.status_code == 200
    assert response.json() == []

def test_create_journal(client):
    response = client.post("/journals/", json={
        "title": "Journal of Testing",
        "country": "US",
        "language": "English",
        "peer_review_type": "double_blind"
    })
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Journal of Testing"
    assert data["id"] is not None

def test_create_journal_with_issns(client):
    response = client.post("/journals/", json={
        "title": "Nature",
        "issns": [
            {"value": "0028-0836", "issn_type": "ISSN"},
            {"value": "1476-4687", "issn_type": "E-ISSN"}
        ],
        "publisher": {"name": "Springer Nature", "country": "UK"}
    })
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Nature"
    assert len(data["issns"]) == 2

def test_get_journal(client):
    create_response = client.post("/journals/", json={"title": "Test Journal"})
    journal_id = create_response.json()["id"]
    response = client.get(f"/journals/{journal_id}")
    assert response.status_code == 200
    assert response.json()["id"] == journal_id

def test_get_journal_not_found(client):
    response = client.get("/journals/nonexistent-id")
    assert response.status_code == 404

def test_list_journals_after_creation(client):
    client.post("/journals/", json={"title": "Journal A"})
    client.post("/journals/", json={"title": "Journal B"})
    response = client.get("/journals/")
    assert response.status_code == 200
    assert len(response.json()) == 2

def test_register_metrics(client):
    create_response = client.post("/journals/", json={"title": "Test Journal"})
    journal_id = create_response.json()["id"]
    response = client.post("/metrics/", json={
        "journal_id": journal_id,
        "year": 2023,
        "quartile": "Q1",
        "impact_factor": 5.123,
        "cite_score": 7.0,
        "h_index": 42
    })
    assert response.status_code == 201
    data = response.json()
    assert data["journal_id"] == journal_id
    assert data["quartile"] == "Q1"
    assert data["impact_factor"] == 5.123

def test_register_metrics_journal_not_found(client):
    response = client.post("/metrics/", json={
        "journal_id": "nonexistent",
        "year": 2023,
        "quartile": "Q1"
    })
    assert response.status_code == 404
