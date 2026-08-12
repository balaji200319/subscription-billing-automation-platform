import httpx

BASE = 'http://localhost:8000'


def test_create_and_list_customer():
    payload = {
        'name': 'Acme Corp',
        'email': 'billing+acme@example.com',
        'phone': '+1234567890',
        'billing_address': '123 Acme Lane',
        'country': 'Wonderland'
    }
    r = httpx.post(f'{BASE}/api/v1/customers', json=payload)
    assert r.status_code == 200
    data = r.json()
    assert data['email'] == payload['email']

    # list
    r2 = httpx.get(f'{BASE}/api/v1/customers')
    assert r2.status_code == 200
    js = r2.json()
    assert 'items' in js and js['total'] >= 1
