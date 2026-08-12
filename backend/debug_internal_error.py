from fastapi.testclient import TestClient
from app.main import app
from fastapi import Request


def exc_handler(request: Request, exc: Exception):
    raise exc

app.add_exception_handler(Exception, exc_handler)

client = TestClient(app)
try:
    r = client.post('/api/v1/auth/register', json={'email': 'testuser@example.com', 'password': 'Password123!'})
    print('status', r.status_code)
    print(r.text)
except Exception as exc:
    import traceback
    traceback.print_exc()