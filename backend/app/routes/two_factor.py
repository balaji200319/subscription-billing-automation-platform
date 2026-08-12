from fastapi import APIRouter, Depends, HTTPException, Request, status
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session
from app.core import security
from app.core.config import settings
from app.repositories.user_repository import UserRepository
from app.services.totp_service import TOTPService
from pydantic import BaseModel

router = APIRouter(prefix='/api/v1/auth/2fa', tags=['auth-2fa'])

async def get_db():
    async with async_session() as session:
        yield session

class VerifyPayload(BaseModel):
    token: str


async def _get_current_user_from_request(request: Request, session: AsyncSession):
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Could not validate credentials',
            headers={'WWW-Authenticate': 'Bearer'},
        )

    token = auth_header.split(' ', 1)[1]
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[security.ALGORITHM])
        user_id = payload.get('sub')
        if user_id is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Could not validate credentials')
    except JWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Could not validate credentials') from exc

    user_repo = UserRepository(session)
    user = await user_repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Could not validate credentials')
    return user


@router.post('/setup')
async def setup_2fa(request: Request, session: AsyncSession = Depends(get_db)):
    current_user = await _get_current_user_from_request(request, session)
    user_repo = UserRepository(session)
    tsvc = TOTPService()
    try:
        secret = tsvc.generate_secret()
    except Exception:
        raise HTTPException(status_code=500, detail='TOTP support not available')
    uri = tsvc.get_provisioning_uri(secret, current_user.email, issuer='MyCompany')
    # save secret temporarily until verified? For simplicity, store secret but not enable
    await user_repo.set_two_factor(current_user, secret, enabled=False)
    return {'provisioning_uri': uri, 'secret': secret}


@router.post('/verify')
async def verify_2fa(payload: VerifyPayload, request: Request, session: AsyncSession = Depends(get_db)):
    current_user = await _get_current_user_from_request(request, session)
    user_repo = UserRepository(session)
    tsvc = TOTPService()
    if not current_user.two_factor_secret:
        raise HTTPException(status_code=400, detail='2FA not setup')
    ok = tsvc.verify(current_user.two_factor_secret, payload.token)
    if not ok:
        raise HTTPException(status_code=400, detail='Invalid token')
    await user_repo.set_two_factor(current_user, current_user.two_factor_secret, enabled=True)
    return {'enabled': True}


@router.post('/disable')
async def disable_2fa(payload: VerifyPayload, request: Request, session: AsyncSession = Depends(get_db)):
    current_user = await _get_current_user_from_request(request, session)
    user_repo = UserRepository(session)
    tsvc = TOTPService()
    if not current_user.two_factor_enabled:
        raise HTTPException(status_code=400, detail='2FA not enabled')
    ok = tsvc.verify(current_user.two_factor_secret, payload.token)
    if not ok:
        raise HTTPException(status_code=400, detail='Invalid token')
    await user_repo.disable_two_factor(current_user)
    return {'enabled': False}
