import httpx

BASE = 'http://localhost:8000'


def test_register_and_login():
    email = 'testuser@example.com'
    pw = 'Password123!'
    # register
    r = httpx.post(f'{BASE}/api/v1/auth/register', json={'email': email, 'password': pw})
    assert r.status_code in (200, 201)
    # login
    r2 = httpx.post(f'{BASE}/api/v1/auth/login', json={'email': email, 'password': pw})
    assert r2.status_code == 200
    data = r2.json()
    assert 'access_token' in data and 'refresh_token' in data
