import psutil
from datetime import datetime, timezone
from time import time
from app.schemas.models import SystemMetricResponse


def collect_disk_io() -> tuple[int, int]:
    try:
        counters = psutil.disk_io_counters()
        return (counters.read_bytes, counters.write_bytes) if counters else (0, 0)
    except (psutil.Error, AttributeError):
        return 0, 0


def collect_network() -> dict:
    try:
        counters = psutil.net_io_counters()
        return {
            "sent": counters.bytes_sent,
            "received": counters.bytes_recv,
            "packets_sent": counters.packets_sent,
            "packets_received": counters.packets_recv,
        }
    except psutil.Error:
        return {"sent": 0, "received": 0, "packets_sent": 0, "packets_received": 0}


def collect_processes(limit: int = 100) -> list[dict]:
    processes = []
    for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent", "status"]):
        try:
            info = proc.info
            processes.append({
                "pid": int(info["pid"]),
                "name": str(info["name"] or "unknown")[:128],
                "cpu_percent": float(info["cpu_percent"] or 0.0),
                "memory_percent": float(info["memory_percent"] or 0.0),
                "status": str(info["status"] or "unknown"),
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    processes.sort(key=lambda item: max(item["cpu_percent"], item["memory_percent"]), reverse=True)
    return processes[:limit]


def collect_cpu_temperature() -> float | None:
    try:
        temperatures = psutil.sensors_temperatures()
        if not temperatures:
            return None
        values = [reading.current for readings in temperatures.values() for reading in readings if reading.current is not None]
        return round(sum(values) / len(values), 2) if values else None
    except (AttributeError, psutil.Error):
        return None


def collect_metrics() -> SystemMetricResponse:
    cpu_percent = psutil.cpu_percent(interval=None)
    cpu_cores = psutil.cpu_percent(interval=None, percpu=True)
    virtual_memory = psutil.virtual_memory()
    disk_read, disk_write = collect_disk_io()
    network = collect_network()

    disk_data = []
    for partition in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(partition.mountpoint)
            disk_data.append({
                "device": partition.device,
                "mountpoint": partition.mountpoint,
                "fstype": partition.fstype,
                "total": usage.total,
                "used": usage.used,
                "free": usage.free,
                "percent": usage.percent,
            })
        except (psutil.Error, OSError):
            continue

    return SystemMetricResponse(
        timestamp=datetime.now(timezone.utc),
        cpu_percent=round(float(cpu_percent), 2),
        cpu_count=psutil.cpu_count(logical=True) or 0,
        cpu_cores=[round(float(value), 2) for value in cpu_cores],
        memory_total=int(virtual_memory.total),
        memory_used=int(virtual_memory.used),
        memory_available=int(virtual_memory.available),
        memory_percent=round(float(virtual_memory.percent), 2),
        disk=disk_data,
        disk_read_bytes=disk_read,
        disk_write_bytes=disk_write,
        network_sent=network["sent"],
        network_received=network["received"],
        network_packets_sent=network["packets_sent"],
        network_packets_received=network["packets_received"],
        uptime_seconds=round(time() - psutil.boot_time(), 2),
        cpu_temperature=collect_cpu_temperature(),
        processes=collect_processes(),
    )
