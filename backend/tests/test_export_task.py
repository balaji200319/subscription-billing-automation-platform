import httpx
import time
import os
from app.export_tasks import export_customers_xlsx_task

BASE = 'http://localhost:8000'


def get_admin_token():
    r = httpx.post(f'{BASE}/api/v1/setup/seed-admin', params={'email':'taskadmin@example.com','password':'testpass'})
    assert r.status_code == 200
    data = r.json()
    return data['access_token'], data['user']['id']


def create_customer(token, payload):
    headers = {'Authorization': f'Bearer {token}'}
    r = httpx.post(f'{BASE}/api/v1/customers', json=payload, headers=headers)
    assert r.status_code == 200
    return r.json()


def test_export_task_creates_file_and_uploads():
    token, admin_id = get_admin_token()
    headers = {'Authorization': f'Bearer {token}'}

    # create some customers
    for i in range(3):
        payload = {
            'name': f'TaskCo {i}',
            'email': f'taskco{i}+{int(time.time())}@example.com',
            'phone': f'+100000000{i}',
            'billing_address': '123 Task St',
            'shipping_address': '123 Task St',
            'country': 'Testland',
            'tax_id': f'TAX{i}'
        }
        create_customer(token, payload)

    filters = {}

    # run the Celery task function synchronously (direct call)
    res = export_customers_xlsx_task.run(filters, actor_id=admin_id)
    assert isinstance(res, dict)
    assert res.get('status') == 'ok', f"Task failed: {res.get('msg')}"
    key = res.get('key')
    assert key, 'No key returned from task'

    # for local storage, key is often like 'exports/customers_<ts>.xlsx'
    download_url = f"{BASE}/uploads/{key}"

    # poll for availability
    timeout = 30
    interval = 1
    found = False
    for _ in range(int(timeout/interval)):
        r = httpx.get(download_url)
        if r.status_code == 200:
            found = True
            break
        time.sleep(interval)
    assert found, f'Export file {download_url} not available within timeout'