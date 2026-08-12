from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session
from app.repositories.user_repository import UserRepository
from app.schemas.auth import UserCreate, Token, UserOut
from app.core.security import verify_password, create_access_token, create_refresh_token
from app.models import RefreshToken
from datetime import datetime, timedelta
from typing import Dict
from sqlalchemy import select

router = APIRouter(prefix="/api/v1/auth", tags=["auth"]) 

async def get_db():
    async with async_session() as session:
        yield session

@router.post('/register', response_model=UserOut)
async def register(user_in: UserCreate, session: AsyncSession = Depends(get_db)):
    repo = UserRepository(session)
    existing = await repo.get_by_email(user_in.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    user = await repo.create(email=user_in.email, password=user_in.password, name=user_in.name)
    return UserOut.from_orm(user)

@router.post('/login', response_model=Token)
async def login(data: Dict[str, str], session: AsyncSession = Depends(get_db), request: Request = None):
    if request is None:
        raise HTTPException(status_code=500, detail='Request context missing')
    email = data.get('email')
    password = data.get('password')
    if not email or not password:
        raise HTTPException(status_code=400, detail='Email and password required')
    repo = UserRepository(session)
    user = await repo.get_by_email(email)
    success = False
    if not user or not verify_password(password, user.hashed_password):
        success = False
        # record failed login
        try:
            from app.repositories.login_repository import LoginRepository
            lr = LoginRepository(session)
            ua = request.headers.get('user-agent')
            ip = request.client.host if request.client else None
            await lr.record_login(user.id if user else None, ip, ua, success=False)
        except Exception:
            pass
        raise HTTPException(status_code=401, detail='Invalid credentials')
    success = True
    access = create_access_token(str(user.id))
    refresh = create_refresh_token(str(user.id))
    # store refresh token
    rt = RefreshToken(user_id=user.id, token=refresh, created_at=datetime.utcnow(), expires_at=datetime.utcnow()+timedelta(days=30))
    session.add(rt)
    await session.commit()
    # record successful login and device
    try:
        from app.repositories.login_repository import LoginRepository
        lr = LoginRepository(session)
        ua = request.headers.get('user-agent')
        ip = request.client.host if request.client else None
        await lr.record_login(str(user.id), ip, ua, success=True)
        # register device (best-effort)
        try:
            device_name = request.headers.get('x-device-name') or ua
            await lr.register_device(str(user.id), device_name, ua)
        except Exception:
            pass
    except Exception:
        pass
    return {"access_token": access, "refresh_token": refresh, "token_type": "bearer"}

@router.post('/refresh', response_model=Token)
async def refresh(payload: Dict[str, str], session: AsyncSession = Depends(get_db)):
    token = payload.get('refresh_token')
    if not token:
        raise HTTPException(status_code=400, detail='refresh_token required')
    # find stored token
    q = select(RefreshToken).where(RefreshToken.token == token, RefreshToken.revoked == False)
    res = await session.execute(q)
    rt = res.scalars().first()
    if not rt:
        raise HTTPException(status_code=401, detail='Invalid refresh token')
    # optional: verify expiry
    access = create_access_token(str(rt.user_id))
    new_refresh = create_refresh_token(str(rt.user_id))
    rt.revoked = True
    session.add(RefreshToken(user_id=rt.user_id, token=new_refresh, created_at=datetime.utcnow(), expires_at=datetime.utcnow()+timedelta(days=30)))
    await session.commit()
    return {"access_token": access, "refresh_token": new_refresh, "token_type": "bearer"}

@router.post('/logout')
async def logout(payload: Dict[str, str], session: AsyncSession = Depends(get_db)):
    token = payload.get('refresh_token')
    if not token:
        raise HTTPException(status_code=400, detail='refresh_token required')
    q = select(RefreshToken).where(RefreshToken.token == token)
    res = await session.execute(q)
    rt = res.scalars().first()
    if rt:
        rt.revoked = True
        session.add(rt)
        await session.commit()
    return {"msg": "logged out"}

# placeholders for forgot/reset/verify
@router.post('/forgot-password')
async def forgot_password(data: Dict[str, str]):
    # send email with reset link (not implemented)
    return {"msg": "If the email exists, a reset link will be sent"}

@router.post('/reset-password')
async def reset_password(data: Dict[str, str]):
    # verify token from email and set new password (not implemented)
    return {"msg": "Password reset endpoint (not yet implemented)"}

@router.get('/verify-email')
async def verify_email(token: str):
    # verify email token (not implemented)
    return {"msg": "Email verification placeholder"}
