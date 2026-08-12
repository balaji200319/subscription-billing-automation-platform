from fastapi import APIRouter, Request, Header, HTTPException
from app.core.secrets import get_secret
from typing import Optional

router = APIRouter(prefix='/api/v1/webhooks', tags=['webhooks'])

@router.post('/stripe')
async def stripe_webhook(request: Request, stripe_signature: Optional[str] = Header(None, alias='Stripe-Signature')):
    body = await request.body()
    # placeholder: if STRIPE_WEBHOOK_SECRET set, verify signature
    secret = get_secret('STRIPE_WEBHOOK_SECRET')
    if secret:
        # in production use stripe SDK to verify signature
        if not stripe_signature:
            raise HTTPException(status_code=400, detail='Missing signature')
        # TODO: verify signature
    # process event (left minimal to avoid replacing existing handlers)
    return {'status': 'received'}

@router.post('/paypal')
async def paypal_webhook(request: Request):
    # placeholder for paypal message verification
    return {'status': 'received'}

@router.post('/razorpay')
async def razorpay_webhook(request: Request, razorpay_signature: Optional[str] = Header(None, alias='X-Razorpay-Signature')):
    secret = get_secret('RAZORPAY_WEBHOOK_SECRET')
    if secret and not razorpay_signature:
        raise HTTPException(status_code=400, detail='Missing signature')
    return {'status': 'received'}
