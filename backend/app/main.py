"""TrustLedger FastAPI application factory, middleware, exception handlers, and routing."""

import asyncio
import logging
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.api.routers import (
    apply_router,
    bhorsha_router,
    consent_router,
    demo_router,
    documents_router,
    fairness_router,
    features_router,
    health_router,
    loans_router,
    score_router,
    stats_router,
    upload_router,
)
from app.api.routers.assistant import router as assistant_router
from app.api.routers.connect import router as connect_router
from app.api.routers.farm import router as farm_router
from app.api.routers.portal import router as portal_router
from app.api.routers.sign_in import purge_old_steps
from app.api.routers.sign_in import router as sign_in_router
from app.config import get_settings
from app.core.features import AllFeaturesMissingError
from app.db.session import get_session_factory
from app.observability import GuardMiddleware, install_log_filter, json_log, metrics_response
from app.privacy.consent import ConsentMissingError
from app.storage import get_store
from app.web import mount_borrower_app, mount_dashboard, mount_downloads

logger = logging.getLogger("trustledger.api")

REPO_ROOT = Path(__file__).resolve().parents[2]


class RequestLoggingAndIDMiddleware(BaseHTTPMiddleware):
    """Middleware attaching X-Request-ID and emitting structured JSON access logs."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        start_time = time.perf_counter()

        response = await call_next(request)

        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
        response.headers["X-Request-ID"] = request_id

        # Structured JSON log entry
        log_payload = {
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
        }
        logger.info(json_log(log_payload))

        return response


def _purge_sign_ins() -> None:
    with get_session_factory()() as db:
        purge_old_steps(db)


async def purge_daily() -> None:
    """Delete expired photos and unfinished sign-ups, at start-up and then once a day."""
    while True:
        try:
            removed = await asyncio.to_thread(lambda: get_store().purge_expired())
            if removed:
                logger.info("Deleted %d expired photos", removed)
        except Exception:
            logger.exception("Photo clean-up failed")
        try:
            await asyncio.to_thread(_purge_sign_ins)
        except Exception:
            logger.exception("Sign-in clean-up failed")
        await asyncio.sleep(24 * 3600)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    task = asyncio.create_task(purge_daily())
    yield
    task.cancel()
    with suppress(asyncio.CancelledError):
        await task


def create_app() -> FastAPI:
    """Create and configure the TrustLedger FastAPI application."""
    application = FastAPI(
        title="TrustLedger API",
        lifespan=lifespan,
        description=(
            "Fair, private, explainable alternative credit scoring for individuals without a bank history in Bangladesh.\n\n"
            "Features:\n"
            "- **Fairness-calibrated scoring**: XGBoost + demographic parity thresholds\n"
            "- **Explainability**: SHAP TreeExplainer attributions with native Bangla translations and actionable tips\n"
            "- **Privacy by design**: Mandatory source consent, Presidio PII scrubbing, zero raw SMS persistence, cascading deletion\n"
            "- **Inclusion reporting**: Quantifiable Inclusion Lift vs legacy collateral/salary-slip banking rules"
        ),
        version="1.0.0",
        # /docs is the public docs site shipped with the dashboard
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_tags=[
            {"name": "System", "description": "Service health checks and version introspection"},
            {
                "name": "Privacy & Consent",
                "description": "Granular data consent and Right-to-be-Forgotten",
            },
            {
                "name": "Scoring & Decisions",
                "description": "Alternative scoring engine and SHAP explanation breakdowns",
            },
            {
                "name": "Fairness & Inclusion",
                "description": "Demographic parity audits and bank rule inclusion lift",
            },
            {
                "name": "Real User Upload",
                "description": "Multi-source upload, in-memory parsing, review and AI validation",
            },
        ],
    )

    install_log_filter()
    settings = get_settings()

    # Middleware order (outermost last): request id/logging -> guard (size, rate limit, metrics) -> CORS
    origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
    application.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=False,  # API keys and bearer tokens are headers, never cookies
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "X-API-Key", "X-Request-ID"],
    )
    application.add_middleware(GuardMiddleware)
    # Compress JSON and the web builds (main.dart.js shrinks ~70%)
    application.add_middleware(GZipMiddleware, minimum_size=1024, compresslevel=6)
    application.add_middleware(RequestLoggingAndIDMiddleware)

    @application.get("/metrics", include_in_schema=False)
    def metrics() -> Response:
        return metrics_response()

    # 3. Exception Handlers
    @application.exception_handler(ConsentMissingError)
    async def consent_missing_handler(request: Request, exc: ConsentMissingError) -> JSONResponse:
        req_id = getattr(request.state, "request_id", None)
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={
                "error": "CONSENT_MISSING",
                "detail": str(exc),
                "request_id": req_id,
            },
            headers={"X-Request-ID": req_id} if req_id else {},
        )

    @application.exception_handler(AllFeaturesMissingError)
    async def all_features_missing_handler(
        request: Request, exc: AllFeaturesMissingError
    ) -> JSONResponse:
        req_id = getattr(request.state, "request_id", None)
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "error": "ALL_FEATURES_MISSING",
                "detail": str(exc),
                "request_id": req_id,
            },
            headers={"X-Request-ID": req_id} if req_id else {},
        )

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        req_id = getattr(request.state, "request_id", None)
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "error": "VALIDATION_ERROR",
                "detail": "Invalid request payload schema",
                "errors": [
                    {"loc": err["loc"], "msg": err["msg"], "type": err["type"]}
                    for err in exc.errors()
                ],
                "request_id": req_id,
            },
            headers={"X-Request-ID": req_id} if req_id else {},
        )

    @application.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        req_id = getattr(request.state, "request_id", None)
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": f"HTTP_{exc.status_code}",
                "detail": exc.detail,
                "request_id": req_id,
            },
            headers={"X-Request-ID": req_id} if req_id else {},
        )

    # 4. Mount Routers
    application.include_router(health_router)
    application.include_router(consent_router)
    application.include_router(bhorsha_router)
    application.include_router(documents_router)
    application.include_router(features_router)
    application.include_router(score_router)
    # Versioned alias (/api/v1/score, /api/v1/explain/{id}) for partners; same handlers, not in the schema twice
    application.include_router(score_router, prefix="/api/v1", include_in_schema=False)
    application.include_router(fairness_router)
    application.include_router(apply_router)
    application.include_router(loans_router)
    application.include_router(demo_router)
    application.include_router(stats_router)
    application.include_router(upload_router)
    application.include_router(farm_router)
    application.include_router(connect_router)
    application.include_router(portal_router)
    application.include_router(sign_in_router)
    application.include_router(assistant_router)

    # 5. Borrower web app at /app, then the lender dashboard at / (same origin, when builds exist).
    #    The dashboard catch-all must stay last.
    def resolve(path: str) -> Path:
        p = Path(path)
        return p if p.is_absolute() else REPO_ROOT / p

    mount_downloads(application)
    mount_borrower_app(application, resolve(settings.BORROWER_WEB_DIR))
    mount_dashboard(application, resolve(settings.DASHBOARD_DIR))

    return application


app: FastAPI = create_app()
