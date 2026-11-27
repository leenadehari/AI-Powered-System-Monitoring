import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.database.session import engine, Base
from app.models.entities import SystemMetric, Anomaly, Alert, DiagnosticHistory
from app.api.routes import router, monitor, connections

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("system-monitor")
settings = get_settings()


async def collection_loop():
    try:
        while True:
            metric = await asyncio.to_thread(monitor.collect_and_store)
            await connections.broadcast({"type": "metrics", "data": metric.model_dump(mode="json")})
            await asyncio.sleep(settings.collection_interval_seconds)
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        logger.exception("Metrics collection loop stopped: %s", exc)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    task = asyncio.create_task(collection_loop())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok", "database": "connected"}


@app.websocket("/ws/metrics")
async def metrics_websocket(websocket: WebSocket):
    await connections.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        connections.disconnect(websocket)
