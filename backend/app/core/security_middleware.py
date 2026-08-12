from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from fastapi import Request as FastAPIRequest

class SecureHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        # Strict-Transport-Security
        response.headers['Strict-Transport-Security'] = 'max-age=63072000; includeSubDomains; preload'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'no-referrer-when-downgrade'
        response.headers['Permissions-Policy'] = "geolocation=()"
        response.headers['X-XSS-Protection'] = '1; mode=block'
        # Content Security Policy - conservative
        response.headers['Content-Security-Policy'] = "default-src 'self' data: 'unsafe-inline' 'unsafe-eval'"
        return response

class CSRFMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, enabled: bool = False):
        super().__init__(app)
        self.enabled = enabled

    async def dispatch(self, request: Request, call_next):
        if not self.enabled:
            return await call_next(request)
        # only enforce for state-changing methods
        if request.method in ('POST','PUT','DELETE','PATCH'):
            header = request.headers.get('x-csrf-token')
            cookie = request.cookies.get('csrf_token')
            if not header or not cookie or header != cookie:
                from fastapi import HTTPException, status
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='CSRF token missing or invalid')
        return await call_next(request)
