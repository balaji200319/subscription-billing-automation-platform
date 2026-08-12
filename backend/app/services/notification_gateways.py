from typing import Dict, Any

class SMSGatewayAdapter:
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        try:
            from twilio.rest import Client
            self.client = Client(self.config.get('twilio_sid'), self.config.get('twilio_token'))
            self.from_number = self.config.get('twilio_from')
        except Exception:
            self.client = None
            self.from_number = None

    def send_sms(self, to: str, body: str) -> Dict[str, Any]:
        if self.client is None:
            raise RuntimeError('Twilio client not configured')
        msg = self.client.messages.create(body=body, from_=self.from_number, to=to)
        return {'sid': getattr(msg, 'sid', None)}


class PushGatewayAdapter:
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        # Placeholder for push providers (FCM, APNs)

    def send_push(self, device_token: str, title: str, body: str, data: Dict[str, Any] = None) -> Dict[str, Any]:
        # Not implemented: return stub
        return {'status': 'not_implemented'}
