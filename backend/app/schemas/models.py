from datetime import datetime
from pydantic import BaseModel, Field


class ProcessMetric(BaseModel):
    pid: int
    name: str
    cpu_percent: float = 0.0
    memory_percent: float = 0.0
    status: str = "unknown"


class DiskMetric(BaseModel):
    device: str
    mountpoint: str
    fstype: str
    total: int
    used: int
    free: int
    percent: float


class SystemMetricResponse(BaseModel):
    id: int | None = None
    timestamp: datetime
    cpu_percent: float
    cpu_count: int
    cpu_cores: list[float]
    memory_total: int
    memory_used: int
    memory_available: int
    memory_percent: float
    disk: list[DiskMetric]
    disk_read_bytes: int
    disk_write_bytes: int
    network_sent: int
    network_received: int
    network_packets_sent: int
    network_packets_received: int
    uptime_seconds: float
    cpu_temperature: float | None = None
    processes: list[ProcessMetric]


class AnomalyResponse(BaseModel):
    id: int
    metric_name: str
    observed_value: float
    baseline_value: float
    severity: str
    timestamp: datetime
    detection_method: str
    explanation: str


class AlertResponse(BaseModel):
    id: int
    anomaly_id: int | None = None
    metric_name: str
    severity: str
    title: str
    message: str
    status: str
    created_at: datetime
    acknowledged_at: datetime | None = None
    resolved_at: datetime | None = None


class DiagnoseRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    log_context: str = Field(default="", max_length=5000)


class DiagnosticResponse(BaseModel):
    id: int | None = None
    problem_summary: str
    evidence: list[str]
    identified_metrics: list[str]
    possible_root_causes: list[str]
    severity: str
    recommendations: list[str]
    troubleshooting_actions: list[str]
    provider_status: str
