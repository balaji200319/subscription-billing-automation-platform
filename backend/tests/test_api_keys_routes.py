from fastapi.testclient import TestClient
from app.main import app
import app.repositories.api_key_repository as api_repo_module
from app.core.deps import require_admin
import datetime

class FakeRepo:
    def __init__(self, session):
        pass

    async def create(self, key, description=None, owner_id=None):
        class APIKeyObj:
            pass
        api = APIKeyObj()
        api.id = 'id1'
        api.key = key
        api.description = description
        api.created_at = datetime.datetime.utcnow()
        api.active = True
        api.revoked = False
        api.owner_id = owner_id
        return api

    async def list(self):
        return []

    async def revoke(self, api_key_id):
        return None

    async def delete(self, api_key_id):
        return None


def test_create_key_with_admin_override(monkeypatch):
    # override repository class used by routes to our FakeRepo
    monkeypatch.setattr(api_repo_module, 'APIKeyRepository', FakeRepo)
    # override admin dependency to bypass role checks
    app.dependency_overrides[require_admin] = lambda: None

    client = TestClient(app)
    resp = client.post('/api/v1/admin/api-keys/', json={'description': 'test-key'})
    assert resp.status_code == 200
    data = resp.json()
    assert 'key' in data
    assert data['description'] == 'test-key'

    # cleanup override
    app.dependency_overrides.pop(require_admin, None)
