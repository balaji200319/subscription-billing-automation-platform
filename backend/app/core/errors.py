from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
import logging

logger = logging.getLogger(__name__)

async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    # ensure consistent error format
    content = {
        'error': {
            'type': 'http_error',
            'status_code': exc.status_code,
            'detail': exc.detail if hasattr(exc, 'detail') else str(exc),
        }
    }
    return JSONResponse(status_code=exc.status_code, content=content)

async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # flatten errors
    errors = []
    for e in exc.errors():
        loc = '.'.join([str(x) for x in e.get('loc', [])])
        errors.append({'loc': loc, 'msg': e.get('msg'), 'type': e.get('type')})
    content = {
        'error': {
            'type': 'validation_error',
            'status_code': 422,
            'detail': 'Validation failed',
            'errors': errors
        }
    }
    return JSONResponse(status_code=422, content=content)

async def generic_exception_handler(request: Request, exc: Exception):
    logger.exception('Unhandled exception')
    content = {
        'error': {
            'type': 'internal_error',
            'status_code': 500,
            'detail': 'Internal server error'
        }
    }
    return JSONResponse(status_code=500, content=content)
