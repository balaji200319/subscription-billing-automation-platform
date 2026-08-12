from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
import uuid
import contextvars
import logging

correlation_id_ctx = contextvars.ContextVar("correlation_id", default=None)

logger = logging.getLogger(__name__)


def get_correlation_id():
    """Return the current request's correlation id (or None)."""
    return correlation_id_ctx.get(None)


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """FastAPI/Starlette middleware that ensures every request has a correlation id.

    - Accepts incoming X-Request-Id header or generates a UUID v4.
    - Stores the id in request.state.correlation_id and a contextvar for log enrichment.
    - Adds X-Request-Id to the response headers.
    """

    async def dispatch(self, request: Request, call_next):
        header_key = "x-request-id"
        # accept header case-insensitively
        incoming = None
        try:
            incoming = request.headers.get('X-Request-Id') or request.headers.get('x-request-id')
        except Exception:
            incoming = None
        cid = incoming or str(uuid.uuid4())
        correlation_id_ctx.set(cid)
        # attach to request for downstream use
        try:
            request.state.correlation_id = cid
        except Exception:
            pass

        # Proceed and ensure header is returned
        try:
            response = await call_next(request)
        except Exception as exc:
            # make sure we still set header on error responses if possible
            logger.exception("Unhandled exception during request processing")
            raise
        try:
            response.headers['X-Request-Id'] = cid
        except Exception:
            pass
        return response
