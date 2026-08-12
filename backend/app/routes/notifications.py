from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session
from typing import Optional, List
from app.core.deps import get_current_user, require_admin
from app.services.notification_service import NotificationService
from pydantic import BaseModel

router = APIRouter(prefix='/api/v1/notifications', tags=['notifications'])

async def get_db():
    async with async_session() as session:
        yield session

class SendNotificationPayload(BaseModel):
    user_id: Optional[str]
    customer_id: Optional[str]
    channels: Optional[List[str]] = ['in_app']
    email_to: Optional[str]
    sms_to: Optional[str]
    push_token: Optional[str]
    title: Optional[str]
    body: Optional[str]

@router.post('/send')
async def send_notification(payload: SendNotificationPayload, session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = NotificationService(session)
    res = await svc.send_multi_channel(user_id=payload.user_id, customer_id=payload.customer_id, channels=payload.channels, email_to=payload.email_to, sms_to=payload.sms_to, push_token=payload.push_token, title=payload.title, body=payload.body)
    return res

@router.get('/')
async def list_notifications(user_id: Optional[str] = Query(None), customer_id: Optional[str] = Query(None), unread_only: bool = Query(False), limit: int = Query(50), offset: int = Query(0), session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = NotificationService(session)
    items = await svc.list_notifications(user_id=user_id, customer_id=customer_id, unread_only=unread_only, limit=limit, offset=offset)
    out = []
    for n in items:
        out.append({"id": str(n.id), "user_id": str(n.user_id) if n.user_id else None, "customer_id": str(n.customer_id) if n.customer_id else None, "type": n.type, "payload": n.payload, "read": n.read, "created_at": n.created_at.isoformat() if n.created_at else None})
    return out

@router.get('/unread-count')
async def unread_count(user_id: Optional[str] = Query(None), customer_id: Optional[str] = Query(None), session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = NotificationService(session)
    c = await svc.unread_count(user_id=user_id, customer_id=customer_id)
    return {"unread": c}

@router.post('/{notification_id}/read')
async def mark_read(notification_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = NotificationService(session)
    try:
        n = await svc.mark_read(notification_id)
        return {"id": str(n.id), "read": n.read}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post('/{notification_id}/unread')
async def mark_unread(notification_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = NotificationService(session)
    try:
        n = await svc.mark_unread(notification_id)
        return {"id": str(n.id), "read": n.read}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get('/{notification_id}')
async def get_notification(notification_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = NotificationService(session)
    n = await svc.repo.get_by_id(notification_id)
    if not n:
        raise HTTPException(status_code=404, detail='notification not found')
    return {"id": str(n.id), "user_id": str(n.user_id) if n.user_id else None, "customer_id": str(n.customer_id) if n.customer_id else None, "type": n.type, "payload": n.payload, "read": n.read, "created_at": n.created_at.isoformat() if n.created_at else None}
