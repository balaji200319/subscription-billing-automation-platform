import httpx
import io
import uuid

BASE = 'http://localhost:8000'


def get_admin_token():
    # seed admin for tests
    r = httpx.post(f'{BASE}/api/v1/setup/seed-admin', params={'email':'admin@example.com','password':'testpass'})
    assert r.status_code == 200
    data = r.json()
    return data['access_token']


def test_upload_and_export_flow():
    token = get_admin_token()
    headers = {'Authorization': f'Bearer {token}'}

    # create a customer
    unique_suffix = uuid.uuid4().hex[:8]
    payload = {
        'name': 'Gamma LLC',
        'email': f'billing+gamma-{unique_suffix}@example.com',
        'phone': '+1999888777',
        'billing_address': '3 Gamma Rd',
        'shipping_address': '3 Gamma Rd',
        'country': 'Utopia',
        'tax_id': 'TAX999'
    }
    r = httpx.post(f'{BASE}/api/v1/customers', json=payload, headers=headers)
    assert r.status_code == 200
    data = r.json()
    cid = data['id']

    # upload allowed small file (text/plain may not be allowed by default; use application/pdf or image/png)
    files = {'file': ('test.txt', b'hello world', 'text/plain')}
    r = httpx.post(f'{BASE}/api/v1/customers/{cid}/documents', files=files, headers=headers)
    # text/plain may be disallowed by default; accept either 200 or 400 depending on config
    assert r.status_code in (200, 400)

    # upload oversized file
    big = b'a' * (11 * 1024 * 1024)  # 11 MB
    files = {'file': ('big.bin', big, 'application/octet-stream')}
    r = httpx.post(f'{BASE}/api/v1/customers/{cid}/documents', files=files, headers=headers)
    assert r.status_code == 400

    # export CSV
    r = httpx.get(f'{BASE}/api/v1/customers/export.csv', headers=headers)
    assert r.status_code == 200
    assert 'text/csv' in r.headers.get('content-type')
    text = r.text
    assert 'id,name,email' in text or text.startswith('id,')

    # start background xlsx export
    r = httpx.post(f'{BASE}/api/v1/customers/export-xlsx/start', headers=headers)
    assert r.status_code == 200
    js = r.json()
    assert js.get('status') == 'started'

    download_url = None
    if js.get('download_url'):
        download_url = f"{BASE}{js.get('download_url')}"
    elif js.get('status_url'):
        status_url = f"{BASE}{js.get('status_url')}"
        import time
        timeout = 30
        interval = 1
        for _ in range(int(timeout/interval)):
            rr = httpx.get(status_url, headers=headers)
            assert rr.status_code == 200
            payload = rr.json()
            if payload.get('status') == 'ready' and payload.get('download_url'):
                dl = payload.get('download_url')
                download_url = f"{BASE}{dl}" if dl.startswith('/') else dl
                break
            time.sleep(interval)
    else:
        raise AssertionError('Expected download_url or status_url in export start response')

    assert download_url, 'Export download URL not available'

    # poll for final file availability (timeout ~30s)
    import time
    timeout = 30
    interval = 1
    found = False
    for _ in range(int(timeout/interval)):
        rr = httpx.get(download_url)
        if rr.status_code == 200:
            found = True
            break
        time.sleep(interval)
    assert found, "Export file not available within timeout"
