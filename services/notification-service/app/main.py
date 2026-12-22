import time
import uuid
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy import text

from app.config import get_settings
from app.database import SessionLocal
from app.logging_config import configure_logging, correlation_id_ctx
from app.routers import events, notifications

settings = get_settings()
logger = configure_logging(settings.service_name, settings.log_level)

app = FastAPI(
    title="CRM Cloud Native - Notification Service",
    description="Microservice de consommation d'événements Dapr Pub/Sub et gestion des notifications.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def correlation_and_logging_middleware(request: Request, call_next):
    corr_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
    token = correlation_id_ctx.set(corr_id)
    start = time.perf_counter()
    try:
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        response.headers["X-Correlation-ID"] = corr_id
        logger.info("%s %s -> %s (%sms)", request.method, request.url.path, response.status_code, duration_ms)
        return response
    except Exception:
        logger.exception("Erreur non gérée sur %s %s", request.method, request.url.path)
        raise
    finally:
        correlation_id_ctx.reset(token)


Instrumentator().instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)

app.include_router(events.router)
app.include_router(notifications.router)


@app.get("/health", tags=["Santé"])
def health() -> dict[str, str]:
    return {"status": "healthy", "service": settings.service_name}


@app.get("/ready", tags=["Santé"])
def ready():
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ready", "service": settings.service_name}
    except Exception as exc:
        logger.error("Échec du test de disponibilité PostgreSQL: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "not_ready", "service": settings.service_name},
        )
    finally:
        db.close()
