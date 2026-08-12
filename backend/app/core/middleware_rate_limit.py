import time
import threading
from starlette.requests import Request
from fastapi import HTTPException, status

# Simple in-memory token bucket rate limiter (per-IP)
class TokenBucket:
    def __init__(self, capacity: int, refill_rate: float):
        self.capacity = capacity
        self.refill_rate = refill_rate
        self.tokens = capacity
        self.last = time.time()
        self.lock = threading.Lock()

    def consume(self, tokens: int = 1) -> bool:
        with self.lock:
            now = time.time()
            elapsed = now - self.last
            self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)
            self.last = now
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

class RateLimiter:
    def __init__(self, calls: int = 100, period: int = 60):
        self.calls = calls
        self.period = period
        self.refill_rate = calls / float(period)
        self.buckets = {}

    def check(self, request: Request):
        # identify client
        client = 'unknown'
        if request.client:
            client = request.client.host
        xff = request.headers.get('x-forwarded-for')
        if xff:
            client = xff.split(',')[0].strip()
        bucket = self.buckets.get(client)
        if bucket is None:
            bucket = TokenBucket(self.calls, self.refill_rate)
            self.buckets[client] = bucket
        ok = bucket.consume(1)
        if not ok:
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail='Too many requests')
        return True

class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, calls: int = 100, period: int = 60):
        super().__init__(app)
        self.limiter = RateLimiter(calls=calls, period=period)

    async def dispatch(self, request: Request, call_next):
        self.limiter.check(request)
        response = await call_next(request)
        return response
