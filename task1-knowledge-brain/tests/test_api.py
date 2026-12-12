from fastapi.testclient import TestClient
from app.main import app

def test_health_and_grounded_query():
    with TestClient(app) as client:
        assert client.get('/health').status_code == 200
        result = client.post('/query', json={'question': 'How do I enable member search filters?'})
    assert result.status_code == 200
    assert result.json()['status'] == 'answered'
    assert result.json()['evidence'][0]['source_url'].startswith('http')

def test_unknown_question_recommends_escalation():
    with TestClient(app) as client:
        result = client.post('/query', json={'question': 'What is the zylophonic orbital workflow?'})
        assert result.json()['status'] == 'insufficient_evidence'
        created = client.post('/escalations', json={'question': 'What is the zylophonic orbital workflow?'})
        assert created.status_code == 200
