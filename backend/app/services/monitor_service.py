from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database.session import SessionLocal
from app.models.entities import SystemMetric, Anomaly, Alert
from app.schemas.models import SystemMetricResponse
from app.collectors.system_collector import collect_metrics
from app.anomaly_detection.engine import AnomalyEngine
from app.core.config import get_settings
import redis
import json


class MonitorService:
    def __init__(self):
        settings = get_settings()
        self.anomaly_engine = AnomalyEngine()
        self.redis = None
        try:
            self.redis = redis.Redis.from_url(settings.redis_url, decode_responses=True, socket_connect_timeout=1)
            self.redis.ping()
        except Exception:
            self.redis = None
        self.redis_ttl = settings.redis_cache_ttl

    def collect_and_store(self) -> SystemMetricResponse:
        metric = collect_metrics()
        with SessionLocal() as db:
            row = SystemMetric(
                timestamp=metric.timestamp,
                cpu_percent=metric.cpu_percent,
                cpu_count=metric.cpu_count,
                cpu_cores=metric.cpu_cores,
                memory_total=metric.memory_total,
                memory_used=metric.memory_used,
                memory_available=metric.memory_available,
                memory_percent=metric.memory_percent,
                disk=[item.model_dump() for item in metric.disk],
                disk_read_bytes=metric.disk_read_bytes,
                disk_write_bytes=metric.disk_write_bytes,
                network_sent=metric.network_sent,
                network_received=metric.network_received,
                network_packets_sent=metric.network_packets_sent,
                network_packets_received=metric.network_packets_received,
                uptime_seconds=metric.uptime_seconds,
                cpu_temperature=metric.cpu_temperature,
                processes=[item.model_dump() for item in metric.processes],
            )
            db.add(row)
            db.flush()
            metric.id = row.id
            self._detect(db, metric)
            db.commit()
        self._cache(metric)
        return metric

    def _detect(self, db: Session, metric: SystemMetricResponse) -> None:
        checks = [
            ("cpu_percent", metric.cpu_percent, 85.0),
            ("memory_percent", metric.memory_percent, 90.0),
        ]
        if metric.disk:
            checks.append(("disk_percent", max(item.percent for item in metric.disk), 90.0))
        checks.extend([
            ("network_sent", float(metric.network_sent), None),
            ("network_received", float(metric.network_received), None),
        ])
        for name, value, threshold in checks:
            result = self.anomaly_engine.detect(name, value, threshold=threshold)
            if result:
                if self._active_alert_exists(db, name):
                    continue
                anomaly = Anomaly(**result, timestamp=metric.timestamp)
                db.add(anomaly)
                db.flush()
                alert = Alert(
                    anomaly_id=anomaly.id,
                    metric_name=name,
                    severity=result["severity"],
                    title=f"{name.replace('_', ' ').title()} anomaly",
                    message=result["explanation"],
                    status="active",
                )
                db.add(alert)

    def _active_alert_exists(self, db: Session, metric_name: str) -> bool:
        return db.scalar(select(Alert).where(Alert.metric_name == metric_name, Alert.status == "active")) is not None

    def _cache(self, metric: SystemMetricResponse) -> None:
        if self.redis:
            try:
                self.redis.set("system:latest", metric.model_dump_json(), ex=self.redis_ttl)
            except Exception:
                pass

    def latest(self) -> dict | None:
        if self.redis:
            try:
                cached = self.redis.get("system:latest")
                if cached:
                    return json.loads(cached)
            except Exception:
                pass
        with SessionLocal() as db:
            row = db.scalar(select(SystemMetric).order_by(SystemMetric.timestamp.desc()))
            return self._metric_dict(row) if row else None

    def history(self, hours: float = 1.0, limit: int = 500) -> list[dict]:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
        with SessionLocal() as db:
            rows = db.scalars(
                select(SystemMetric).where(SystemMetric.timestamp >= cutoff)
                .order_by(SystemMetric.timestamp.desc()).limit(limit)
            ).all()
            return [self._metric_dict(row) for row in reversed(rows)]

    def _metric_dict(self, row: SystemMetric) -> dict:
        return {
            "id": row.id,
            "timestamp": row.timestamp.isoformat(),
            "cpu_percent": row.cpu_percent,
            "cpu_count": row.cpu_count,
            "cpu_cores": row.cpu_cores,
            "memory_total": row.memory_total,
            "memory_used": row.memory_used,
            "memory_available": row.memory_available,
            "memory_percent": row.memory_percent,
            "disk": row.disk,
            "disk_read_bytes": row.disk_read_bytes,
            "disk_write_bytes": row.disk_write_bytes,
            "network_sent": row.network_sent,
            "network_received": row.network_received,
            "network_packets_sent": row.network_packets_sent,
            "network_packets_received": row.network_packets_received,
            "uptime_seconds": row.uptime_seconds,
            "cpu_temperature": row.cpu_temperature,
            "processes": row.processes,
        }
