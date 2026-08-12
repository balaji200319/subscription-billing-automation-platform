import secrets
from app.repositories.api_key_repository import APIKeyRepository
from typing import Optional

class APIKeyService:
    def __init__(self, repo: APIKeyRepository):
        self.repo = repo

    def generate_key(self) -> str:
        # generate a cryptographically secure key; keep it relatively short for headers
        return secrets.token_urlsafe(32)

    async def create_key(self, description: Optional[str] = None, owner_id: Optional[str] = None):
        key = self.generate_key()
        return await self.repo.create(key=key, description=description, owner_id=owner_id)
