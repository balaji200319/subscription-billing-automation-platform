from typing import Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.payment_repository import PaymentRepository
from app.repositories.invoice_repository import InvoiceRepository
from app.repositories.customer_repository import CustomerRepository
from app.services.gateways import StripeAdapter, RazorpayAdapter, BaseGatewayAdapter, GatewayError
from app.models import Payment, PaymentMethod
from datetime import datetime

class PaymentService:
    def __init__(self, session: AsyncSession, config: Dict[str, Any] = None):
        self.session = session
        self.repo = PaymentRepository(session)
        self.invoice_repo = InvoiceRepository(session)
        self.customer_repo = CustomerRepository(session)
        self.config = config or {}
        # adapters cache
        self.adapters = {}

    def _get_adapter(self, provider: str) -> BaseGatewayAdapter:
        provider = (provider or '').lower()
        if provider == 'stripe':
            if 'stripe' not in self.adapters:
                self.adapters['stripe'] = StripeAdapter(self.config.get('stripe', {}))
            return self.adapters['stripe']
        if provider == 'razorpay':
            if 'razorpay' not in self.adapters:
                self.adapters['razorpay'] = RazorpayAdapter(self.config.get('razorpay', {}))
            return self.adapters['razorpay']
        # default: raise
        raise GatewayError(f'no adapter for provider {provider}')

    async def record_payment(self, invoice_id: Optional[str], amount: float, currency: str = 'USD', provider: Optional[str] = None, provider_txn_id: Optional[str] = None, status: str = 'pending') -> Payment:
        p = Payment(invoice_id=invoice_id, amount=amount, currency=currency, provider=provider, provider_txn_id=provider_txn_id, status=status)
        return await self.repo.create_payment(p)

    async def charge_using_saved_method(self, customer_id: str, method_id: str, amount: float, currency: str = 'USD', description: str = None) -> Dict[str, Any]:
        method = await self.repo.get_payment_method(method_id)
        if not method:
            raise ValueError('payment method not found')
        adapter = self._get_adapter(method.provider)
        # provider-specific create
        if hasattr(adapter, 'create_charge'):
            res = adapter.create_charge(amount, currency, method.token, description=description)
            # record payment
            pay = await self.record_payment(None, amount, currency, provider=method.provider, provider_txn_id=res.get('id') or res.get('payment_intent') , status='succeeded' if res else 'pending')
            return {'payment_id': str(pay.id), 'provider_response': res}
        else:
            raise GatewayError('adapter does not support direct charge')

    async def create_payment_method_for_customer(self, customer_id: str, provider: str, token: str, card_meta: Dict[str, Any] = None, is_default: bool=False):
        pm = PaymentMethod(customer_id=customer_id, provider=provider, token=token, provider_customer_id=card_meta.get('customer_id') if card_meta else None, card_brand=card_meta.get('brand') if card_meta else None, last4=card_meta.get('last4') if card_meta else None, exp_month=card_meta.get('exp_month') if card_meta else None, exp_year=card_meta.get('exp_year') if card_meta else None, is_default=is_default)
        created = await self.repo.create_payment_method(pm)
        return created

    async def list_payment_methods(self, customer_id: str):
        return await self.repo.list_payment_methods(customer_id)

    async def refund_payment(self, payment_id: str, amount: Optional[float] = None) -> Dict[str, Any]:
        p = await self.repo.get_by_id(payment_id)
        if not p:
            raise ValueError('payment not found')
        if not p.provider:
            raise ValueError('payment has no provider')
        adapter = self._get_adapter(p.provider)
        res = adapter.refund(p.provider_txn_id, amount=amount)
        # mark refunded
        p.status = 'refunded'
        await self.repo.update(p)
        return {'refund': res}

    async def handle_webhook_event(self, provider: str, payload: bytes, headers: Dict[str, Any]) -> Dict[str, Any]:
        adapter = self._get_adapter(provider)
        event = adapter.verify_webhook(payload, headers)
        # simplistic handling
        etype = getattr(event, 'type', None) or (event.get('type') if isinstance(event, dict) else None)
        # for stripe, event['data']['object'] contains payment intent or charge
        if provider == 'stripe':
            # event may be stripe.Event
            obj = event['data']['object'] if isinstance(event, dict) else None
            if etype == 'payment_intent.succeeded':
                pi = obj
                # record payment
                amt = (pi.get('amount') or pi.amount) / 100.0
                provider_txn = pi.get('id') or getattr(pi, 'id', None)
                inv = None
                # try metadata->invoice_id
                meta = pi.get('metadata', {}) if isinstance(pi, dict) else getattr(pi, 'metadata', {})
                invoice_id = meta.get('invoice_id') if meta else None
                payment = await self.record_payment(invoice_id, amt, currency=(pi.get('currency') or 'USD'), provider='stripe', provider_txn_id=provider_txn, status='succeeded')
                return {'handled': True, 'payment_id': str(payment.id)}
            if etype == 'payment_intent.payment_failed':
                pi = event['data']['object']
                amt = (pi.get('amount') or pi.amount) / 100.0
                provider_txn = pi.get('id')
                # record failed
                payment = await self.record_payment(None, amt, currency=(pi.get('currency') or 'USD'), provider='stripe', provider_txn_id=provider_txn, status='failed')
                return {'handled': True, 'payment_id': str(payment.id)}
        # fallback
        return {'handled': False}
