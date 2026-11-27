from datetime import datetime, timezone
from sqlalchemy import DateTime, Float, Integer, String, Text, Boolean, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SystemMetric(Base):
    __tablename__ = "system_metrics"
    id: Mapped[int] = mapped_column(primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    cpu_percent: Mapped[float] = mapped_column(Float)
    cpu_count: Mapped[int] = mapped_column(Integer)
    cpu_cores: Mapped[list] = mapped_column(JSON)
    memory_total: Mapped[int] = mapped_column(Integer)
    memory_used: Mapped[int] = mapped_column(Integer)
    memory_available: Mapped[int] = mapped_column(Integer)
    memory_percent: Mapped[float] = mapped_column(Float)
    disk: Mapped[list] = mapped_column(JSON)
    disk_read_bytes: Mapped[int] = mapped_column(Integer)
    disk_write_bytes: Mapped[int] = mapped_column(Integer)
    network_sent: Mapped[int] = mapped_column(Integer)
    network_received: Mapped[int] = mapped_column(Integer)
    network_packets_sent: Mapped[int] = mapped_column(Integer)
    network_packets_received: Mapped[int] = mapped_column(Integer)
    uptime_seconds: Mapped[float] = mapped_column(Float)
    cpu_temperature: Mapped[float | None] = mapped_column(Float, nullable=True)
    processes: Mapped[list] = mapped_column(JSON)

    __table_args__ = (Index("ix_metrics_timestamp", "timestamp"),)


class Anomaly(Base):
    __tablename__ = "anomalies"
    id: Mapped[int] = mapped_column(primary_key=True)
    metric_name: Mapped[str] = mapped_column(String(64), index=True)
    observed_value: Mapped[float] = mapped_column(Float)
    baseline_value: Mapped[float] = mapped_column(Float)
    severity: Mapped[str] = mapped_column(String(16), index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    detection_method: Mapped[str] = mapped_column(String(64))
    explanation: Mapped[str] = mapped_column(Text)


class Alert(Base):
    __tablename__ = "alerts"
    id: Mapped[int] = mapped_column(primary_key=True)
    anomaly_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    metric_name: Mapped[str] = mapped_column(String(64), index=True)
    severity: Mapped[str] = mapped_column(String(16), index=True)
    title: Mapped[str] = mapped_column(String(128))
    message: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), default="active", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DiagnosticHistory(Base):
    __tablename__ = "diagnostic_history"
    id: Mapped[int] = mapped_column(primary_key=True)
    question: Mapped[str] = mapped_column(Text)
    response: Mapped[str] = mapped_column(Text)
    provider_status: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
