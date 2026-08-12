from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

payload = {
    'name': 'Beta Corp',
    'email': 'billing+beta@example.com',
    'phone': '+1987654321',
    'billing_address': '1 Beta Way',
    'shipping_address': '1 Beta Way',
    'country': 'Nowhere',
    'tax_id': 'TAX123',
}

r = client.post('/api/v1/customers', json=payload)
print('STATUS', r.status_code)
try:
    print('JSON:', r.json())
except Exception:
    print('TEXT:', r.text)
