from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_verify_endpoint_returns_claim_evidence_and_summary():
    response = client.post("/api/verify", json={
        "reference": "Returns are accepted within 30 days.",
        "answer": "Returns are accepted within 30 days.",
    })
    assert response.status_code == 200
    body = response.json()
    assert body["claims"][0]["verdict"] == "SUPPORTED"
    assert body["claims"][0]["evidence"] == ["Returns are accepted within 30 days."]
    assert body["summary"]["total"] == 1
