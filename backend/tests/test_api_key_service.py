import asyncio
import datetime
from app.services.api_key_service import APIKeyService

class FakeRepo:
    def __init__(self, session):
        self.created = None

    async def create(self, key, description=None, owner_id=None):
        class APIKeyObj:
            pass
        api = APIKeyObj()
        api.id = 'fake-id'
        api.key = key
        api.description = description
        api.created_at = datetime.datetime.utcnow()
        return api


def test_generate_key_and_create():
    repo = FakeRepo(None)
    svc = APIKeyService(repo)
    key = svc.generate_key()
    assert isinstance(key, str)
    assert len(key) > 0
    # call async create_key
    api = asyncio.run(svc.create_key(description='test-desc', owner_id='owner-1'))
    assert hasattr(api, 'key')
    assert api.description == 'test-desc'
