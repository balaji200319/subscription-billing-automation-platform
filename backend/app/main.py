import os
import logging
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session, get_engine, Base

# configure logging early so other modules pick it up
from app.core.logging_config import configure_logging

# Import extra models so their tables are included in metadata creation.
import app.models_extras  # noqa: F401

configure_logging()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Billing Automation API", version="0.1.0")

# Optional Prometheus metrics if prometheus-fastapi-instrumentator is installed
try:
    from prometheus_fastapi_instrumentator import Instrumentator
    Instrumentator().instrument(app).expose(app)
except Exception:
    # prometheus instrumentation not available; install prometheus-fastapi-instrumentator in production to enable /metrics
    pass

# serve uploaded files
from fastapi.staticfiles import StaticFiles
uploads_dir = os.path.join(os.getcwd(), 'uploads')
if not os.path.exists(uploads_dir):
    try:
        os.makedirs(uploads_dir, exist_ok=True)
    except Exception:
        pass
app.mount('/uploads', StaticFiles(directory=uploads_dir), name='uploads')

origins = ["*"]  # replace with frontend URL in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# include routers
from app.routes import auth as auth_router
from app.routes import customers as customers_router
from app.routes import plans as plans_router
from app.routes import subscriptions as subscriptions_router
from app.routes import setup as setup_router
from app.routes import export_status as export_status_router
from app.routes import billing as billing_router
from app.routes import coupons as coupons_router
app.include_router(auth_router.router)
app.include_router(customers_router.router)
app.include_router(plans_router.router)
app.include_router(subscriptions_router.router)
app.include_router(setup_router.router)
app.include_router(export_status_router.router)
app.include_router(billing_router.router)
app.include_router(coupons_router.router)
from app.routes import invoices as invoices_router
app.include_router(invoices_router.router)
from app.routes import payments as payments_router
app.include_router(payments_router.router)
from app.routes import retries as retries_router
app.include_router(retries_router.router)
from app.routes import notifications as notifications_router
app.include_router(notifications_router.router)
from app.routes import admin_dashboard as admin_dashboard_router
app.include_router(admin_dashboard_router.router)
from app.routes import portal as portal_router
app.include_router(portal_router.router)
from app.routes import usages as usages_router
app.include_router(usages_router.router)
from app.routes import reports as reports_router
app.include_router(reports_router.router)
from app.routes import analytics as analytics_router
app.include_router(analytics_router.router)
from app.routes import two_factor as two_factor_router
app.include_router(two_factor_router.router)

# Security middlewares
from app.core.middleware_rate_limit import RateLimiter
from app.core.security_middleware import SecureHeadersMiddleware, CSRFMiddleware
from app.core.middleware_correlation import CorrelationIdMiddleware

# configure and add middlewares
from app.core.middleware_rate_limit import RateLimitMiddleware

app.add_middleware(RateLimitMiddleware, calls=200, period=60)
# correlation id middleware should come early so other middlewares and handlers see the id
app.add_middleware(CorrelationIdMiddleware)
app.add_middleware(SecureHeadersMiddleware)
# enable CSRF based on config
from app.core.config import settings
app.add_middleware(CSRFMiddleware, enabled=False)


@app.on_event("startup")
async def create_db_schema() -> None:
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@app.get("/health")
async def health():
    logger.info("Health check requested")
    return {"status": "ok"}


@app.get("/api/v1/hello")
async def hello():
    return {"message": "Hello from Billing Automation API"}


async def get_db() -> AsyncSession:
    async with async_session() as session:
        yield session


@app.get("/api/v1/db-health")
async def db_health(session: AsyncSession = Depends(get_db)):
    try:
        result = await session.execute(text("SELECT 1"))
        one = result.scalar_one()
        if one != 1:
            raise HTTPException(status_code=500, detail="Unexpected database response")
        return {"database": "ok"}
    except Exception as e:
        logger.exception("Database health check failed")
        raise HTTPException(status_code=500, detail=str(e))


# register global error handlers for consistent API errors
from app.core.errors import http_exception_handler, validation_exception_handler, generic_exception_handler
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

# include API keys & webhooks routes
from app.routes import api_keys as api_keys_router
from app.routes import webhooks as webhooks_router
app.include_router(api_keys_router.router)
app.include_router(webhooks_router.router)
