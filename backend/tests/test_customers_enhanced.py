import httpx
import uuid

BASE = 'http://localhost:8000'


def test_customer_lifecycle_and_notes_and_tags_and_docs():
    unique_suffix = uuid.uuid4().hex[:8]
    payload = {
        'name': 'Beta Corp',
        'email': f'billing+beta-{unique_suffix}@example.com',
        'phone': '+1987654321',
        'billing_address': '1 Beta Way',
        'shipping_address': '1 Beta Way',
        'country': 'Nowhere',
        'tax_id': 'TAX123',
    }
    r = httpx.post(f'{BASE}/api/v1/customers', json=payload)
    assert r.status_code == 200
    data = r.json()
    cid = data['id']

    r = httpx.post(f'{BASE}/api/v1/customers/{cid}/tags', json={'name': 'vip'})
    assert r.status_code == 200

    r = httpx.post(f'{BASE}/api/v1/customers/{cid}/notes', json={'body': 'Important note'})
    assert r.status_code == 200

    files = {'file': ('test.txt', b'hello world')}
    r = httpx.post(f'{BASE}/api/v1/customers/{cid}/documents', files=files)
    assert r.status_code == 200
    doc = r.json()
    assert 'id' in doc

    r = httpx.post(f'{BASE}/api/v1/customers/{cid}/archive')
    assert r.status_code == 200

    r = httpx.post(f'{BASE}/api/v1/customers/{cid}/restore')
    assert r.status_code == 200

    r = httpx.get(f'{BASE}/api/v1/customers/export.csv')
    assert r.status_code == 200
    assert 'text/csv' in r.headers.get('content-type')

    csv_data = 'name,email,phone,country\nACME,billing+acme2@example.com,+111,Wonderland\n'
    files = {'file': ('import.csv', csv_data)}
    r = httpx.post(f'{BASE}/api/v1/customers/bulk-import', files=files)
    assert r.status_code == 200
    js = r.json()
    assert 'created' in js
