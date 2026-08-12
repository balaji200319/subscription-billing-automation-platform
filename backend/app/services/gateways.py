from typing import Any, Dict

class GatewayError(Exception):
    pass


class BaseGatewayAdapter:
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}

    def create_charge(self, amount: float, currency: str, payment_method_token: str, description: str = None) -> Dict[str, Any]:
        raise NotImplementedError()

    def create_payment_intent(self, amount: float, currency: str, customer: Dict[str, Any] = None, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        raise NotImplementedError()

    def refund(self, provider_txn_id: str, amount: float = None) -> Dict[str, Any]:
        raise NotImplementedError()

    def verify_webhook(self, payload: bytes, headers: Dict[str, Any]) -> Dict[str, Any]:
        """Return parsed event dict if valid or raise GatewayError"""
        raise NotImplementedError()


class StripeAdapter(BaseGatewayAdapter):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        try:
            import stripe
            self.stripe = stripe
            self.stripe.api_key = config.get('stripe_secret') if config else None
        except Exception:
            self.stripe = None

    def create_payment_intent(self, amount: float, currency: str, customer: Dict[str, Any] = None, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        if self.stripe is None:
            raise GatewayError('stripe library not installed or not configured')
        intent = self.stripe.PaymentIntent.create(amount=int(amount*100), currency=currency.lower(), metadata=metadata or {})
        return intent

    def refund(self, provider_txn_id: str, amount: float = None) -> Dict[str, Any]:
        if self.stripe is None:
            raise GatewayError('stripe library not installed or not configured')
        params = {'payment_intent': provider_txn_id}
        if amount:
            params['amount'] = int(amount * 100)
        r = self.stripe.Refund.create(**params)
        return r

    def verify_webhook(self, payload: bytes, headers: Dict[str, Any]) -> Dict[str, Any]:
        if self.stripe is None:
            raise GatewayError('stripe library not installed or not configured')
        sig_header = headers.get('stripe-signature')
        endpoint_secret = self.config.get('webhook_secret')
        try:
            event = self.stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
            return event
        except Exception as e:
            raise GatewayError(str(e))


class RazorpayAdapter(BaseGatewayAdapter):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        try:
            import razorpay
            self.razorpay = razorpay
            self.client = razorpay.Client(auth=(config.get('key_id'), config.get('key_secret')))
        except Exception:
            self.razorpay = None
            self.client = None

    def create_charge(self, amount: float, currency: str, payment_method_token: str, description: str = None) -> Dict[str, Any]:
        if self.client is None:
            raise GatewayError('razorpay client not available')
        # Typically razorpay uses orders and capture flow; this is a simplified placeholder
        order = self.client.order.create({'amount': int(amount*100), 'currency': currency, 'receipt': description or 'receipt'})
        return order

    def refund(self, provider_txn_id: str, amount: float = None) -> Dict[str, Any]:
        if self.client is None:
            raise GatewayError('razorpay client not available')
        params = {}
        if amount:
            params['amount'] = int(amount*100)
        r = self.client.payment.refund(provider_txn_id, params)
        return r

    def verify_webhook(self, payload: bytes, headers: Dict[str, Any]) -> Dict[str, Any]:
        # razorpay webhook verification omitted for brevity
        raise GatewayError('webhook verification not implemented for razorpay')


class PayPalAdapter(BaseGatewayAdapter):
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        # Placeholder: real implementation would use paypal SDK

    def verify_webhook(self, payload: bytes, headers: Dict[str, Any]) -> Dict[str, Any]:
        raise GatewayError('paypal integration not implemented')
