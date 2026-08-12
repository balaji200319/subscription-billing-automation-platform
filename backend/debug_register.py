from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
email = 'testuser@example.com'
pw = 'Password123!'
r = client.post('/api/v1/auth/register', json={'email': email, 'password': pw, 'name': 'Test User'})
print('STATUS', r.status_code)
print(r.text)
try:
    print('JSON:', r.json())
except Exception as e:
    print('Could not parse JSON:', e)
