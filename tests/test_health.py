import asyncio
import httpx


def test_health_endpoint():
    resp = httpx.get('http://localhost:8000/health', timeout=5.0)
    assert resp.status_code == 200
    assert resp.json().get('status') == 'ok'
