from fastapi.testclient import TestClient
from app.main import app

def test_analyze_returns_scope_estimate_and_proposal(monkeypatch):
    async def fake(reqs): return [{**r, 'evidence': [], 'feasibility': 'requires clarification'} for r in reqs]
    monkeypatch.setattr('app.main.feasibility', fake)
    with TestClient(app) as client:
        result = client.post('/analyze', json={'transcript': 'Client needs website search filters and a mobile experience by next month.'})
    assert result.status_code == 200
    body = result.json()
    assert body['estimate']['total_hours']['likely'] > 0
    assert body['approval']['delivery_allowed'] is False
