from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.database.session import get_db
from app.models.entities import SystemMetric, Anomaly, Alert, DiagnosticHistory
from app.schemas.models import DiagnoseRequest, DiagnosticResponse
from app.collectors.system_collector import collect_metrics
from app.services.monitor_service import MonitorService
from app.core.config import get_settings
from app.ai.diagnostics import DiagnosticService
from app.websocket.manager import ConnectionManager

router = APIRouter(prefix="/api/v1")
monitor = MonitorService()
settings = get_settings()
diagnostics = DiagnosticService(settings)
connections = ConnectionManager()


def alert_status(db: Session, alert_id: int, status: str) -> Alert:
    alert = db.get(Alert, alert_id)
    if not alert:
        raise HTTPException(404, "Alert not found")
    alert.status = status
    now = datetime.now(timezone.utc)
    if status == "acknowledged":
        alert.acknowledged_at = now
    elif status == "resolved":
        alert.resolved_at = now
    db.commit()
    db.refresh(alert)
    return alert


@router.get("/system/overview")
def system_overview(db: Session = Depends(get_db)):
    latest = monitor.latest()
    active = db.scalar(select(func.count(Alert.id)).where(Alert.status == "active")) or 0
    anomaly_count = db.scalar(select(func.count(Anomaly.id))) or 0
    return {
        "latest": latest,
        "active_alerts": active,
        "total_anomalies": anomaly_count,
        "health": "warning" if active else "healthy",
    }


@router.get("/system/cpu")
def cpu(db: Session = Depends(get_db)):
    return monitor.latest() or collect_metrics().model_dump()


@router.get("/system/memory")
def memory():
    latest = monitor.latest()
    if latest:
        return {key: latest[key] for key in ("memory_total", "memory_used", "memory_available", "memory_percent")}
    return collect_metrics().model_dump()


@router.get("/system/disk")
def disk():
    latest = monitor.latest()
    if latest:
        return latest["disk"]
    return collect_metrics().disk


@router.get("/system/network")
def network():
    latest = monitor.latest()
    if latest:
        return {key: latest[key] for key in (
            "network_sent", "network_received", "network_packets_sent", "network_packets_received"
        )}
    return collect_metrics().model_dump()


@router.get("/system/processes")
def processes(limit: int = Query(default=100, ge=1, le=500)):
    latest = monitor.latest()
    items = latest["processes"] if latest else collect_metrics().processes
    return items[:limit]


@router.get("/metrics/latest")
def latest_metrics():
    metric = monitor.latest()
    if not metric:
        raise HTTPException(404, "No metrics collected yet")
    return metric


@router.get("/metrics/history")
def metric_history(hours: float = Query(default=1.0, gt=0, le=24), limit: int = Query(default=500, ge=1, le=5000)):
    return monitor.history(hours=hours, limit=limit)


@router.get("/metrics/summary")
def metric_summary(hours: float = Query(default=1.0, gt=0, le=24)):
    rows = monitor.history(hours=hours, limit=5000)
    if not rows:
        return {"count": 0, "cpu": None, "memory": None}
    def stats(field):
        values = [float(row[field]) for row in rows]
        return {"average": round(sum(values) / len(values), 2), "minimum": min(values), "maximum": max(values)}
    return {"count": len(rows), "cpu": stats("cpu_percent"), "memory": stats("memory_percent")}


@router.get("/anomalies")
def anomalies(db: Session = Depends(get_db), severity: str | None = None,
              metric_name: str | None = None, limit: int = Query(default=100, ge=1, le=1000)):
    query = select(Anomaly).order_by(Anomaly.timestamp.desc())
    if severity:
        query = query.where(Anomaly.severity == severity)
    if metric_name:
        query = query.where(Anomaly.metric_name == metric_name)
    return db.scalars(query.limit(limit)).all()


@router.get("/anomalies/summary")
def anomaly_summary(db: Session = Depends(get_db)):
    rows = db.execute(select(Anomaly.severity, func.count(Anomaly.id)).group_by(Anomaly.severity)).all()
    return {"by_severity": {severity: count for severity, count in rows}}


@router.get("/anomalies/{anomaly_id}")
def anomaly_detail(anomaly_id: int, db: Session = Depends(get_db)):
    item = db.get(Anomaly, anomaly_id)
    if not item:
        raise HTTPException(404, "Anomaly not found")
    return item


@router.get("/alerts")
def alerts(db: Session = Depends(get_db), status: str | None = None,
           limit: int = Query(default=100, ge=1, le=1000)):
    query = select(Alert).order_by(Alert.created_at.desc())
    if status:
        query = query.where(Alert.status == status)
    return db.scalars(query.limit(limit)).all()


@router.get("/alerts/active")
def active_alerts(db: Session = Depends(get_db)):
    return db.scalars(select(Alert).where(Alert.status == "active").order_by(Alert.created_at.desc())).all()


@router.patch("/alerts/{alert_id}/acknowledge")
def acknowledge_alert(alert_id: int, db: Session = Depends(get_db)):
    return alert_status(db, alert_id, "acknowledged")


@router.patch("/alerts/{alert_id}/resolve")
def resolve_alert(alert_id: int, db: Session = Depends(get_db)):
    return alert_status(db, alert_id, "resolved")


def prepare_context(question: str, log_context: str = "") -> dict:
    latest = monitor.latest() or {}
    recent = monitor.history(hours=1, limit=60)
    return {
        "question": question,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "latest_metrics": latest,
        "trend": {
            "cpu_average": round(sum(x.get("cpu_percent", 0) for x in recent) / max(len(recent), 1), 2),
            "memory_average": round(sum(x.get("memory_percent", 0) for x in recent) / max(len(recent), 1), 2),
            "samples": len(recent),
        },
        "top_processes": (latest.get("processes") or [])[:10],
        "sanitized_logs": __import__("app.ai.diagnostics", fromlist=["sanitize_context"]).sanitize_context(log_context),
        "identified_metrics": [key for key in ("cpu_percent", "memory_percent") if latest.get(key) is not None],
        "severity": "High" if latest.get("cpu_percent", 0) >= 85 or latest.get("memory_percent", 0) >= 90 else "Medium",
    }


@router.post("/ai/diagnose", response_model=DiagnosticResponse)
async def diagnose(request: DiagnoseRequest, db: Session = Depends(get_db)):
    context = prepare_context(request.question, request.log_context)
    response = await diagnostics.diagnose(request.question, context)
    record = DiagnosticHistory(
        question=request.question[:2000],
        response=__import__("json").dumps(response),
        provider_status=response["provider_status"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return DiagnosticResponse(id=record.id, **response)


@router.post("/ai/chat", response_model=DiagnosticResponse)
async def chat(request: DiagnoseRequest, db: Session = Depends(get_db)):
    return await diagnose(request, db)


@router.get("/ai/diagnostics/history")
def diagnostic_history(db: Session = Depends(get_db), limit: int = Query(default=50, ge=1, le=200)):
    return db.scalars(select(DiagnosticHistory).order_by(DiagnosticHistory.created_at.desc()).limit(limit)).all()


@router.get("/config")
def public_config():
    return {
        "collection_interval_seconds": settings.collection_interval_seconds,
        "llm_provider": settings.llm_provider or "not-configured",
        "redis_configured": bool(settings.redis_url),
        "environment": settings.environment,
    }


@router.patch("/config")
def update_config():
    return {"message": "Runtime configuration updates require restarting the service."}
