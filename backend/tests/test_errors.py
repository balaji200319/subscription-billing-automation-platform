from fastapi.testclient import TestClient
from app.main import app


def test_validation_error_format():
    client = TestClient(app)
    # calling verify without body should trigger a validation error
    resp = client.post("/api/v1/auth/2fa/verify", json={})
    assert resp.status_code == 422
    data = resp.json()
    assert 'error' in data
    assert data['error']['type'] == 'validation_error'
    assert 'errors' in data['error']
