
import logging
import time
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles

from app.api.routes import health, incidents, logs, investigations
from app.api.routes.scenarios import router as scenarios_router
from app.api.routes.deployments import router as deployments_router

from app.api.routes.deployment_correlations import (
    router as deployment_correlations_router,
)

from app.api.routes.metrics import router as metrics_router
from app.api.routes.runbooks import router as runbooks_router
from app.api.routes.remediation_actions import router as remediation_actions_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("opspilot.request")

app = FastAPI(
    title="OpsPilot AI",
    description="AI-powered production incident investigation platform",
    version="0.1.0",
)

app.include_router(
    health.router,
    prefix="/api/v1",
    tags=["Health"],
)

app.include_router(
    logs.router,
    prefix="/api/v1/logs",
    tags=["Logs"],
)

app.include_router(
    incidents.router,
    prefix="/api/v1/incidents",
    tags=["Incidents"],
)

app.include_router(
    investigations.router,
    prefix="/api/v1/investigations",
    tags=["Investigations"],
)

@app.get("/")
async def root():
    return {
        "message": "Welcome to OpsPilot AI",
        "status": "running",
    }

app.include_router(scenarios_router)
app.include_router(deployments_router)
app.include_router(deployment_correlations_router)
app.include_router(metrics_router)
app.include_router(runbooks_router)
app.include_router(remediation_actions_router)


@app.middleware("http")
async def request_observability(request: Request, call_next):
    supplied_id = request.headers.get("X-Request-ID", "")
    valid_id = supplied_id and len(supplied_id) <= 64 and all(
        character.isalnum() or character in "-_" for character in supplied_id
    )
    request_id = supplied_id if valid_id else str(uuid4())
    started = time.perf_counter()
    try:
        response = await call_next(request)
        logger.info(
            "request_completed request_id=%s method=%s path=%s status_code=%s duration_ms=%.2f",
            request_id, request.method, request.url.path, response.status_code,
            (time.perf_counter() - started) * 1000,
        )
        response.headers["X-Request-ID"] = request_id
        return response
    except Exception:
        logger.exception(
            "request_failed request_id=%s method=%s path=%s",
            request_id, request.method, request.url.path,
        )
        raise


frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/dashboard", StaticFiles(directory=frontend_dir, html=True), name="dashboard")