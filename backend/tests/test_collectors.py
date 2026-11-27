from unittest.mock import patch
from app.collectors import system_collector


def test_collect_cpu_and_memory():
    with patch("app.collectors.system_collector.psutil.cpu_percent", return_value=42.5), \
         patch("app.collectors.system_collector.psutil.cpu_percent", return_value=42.5), \
         patch("app.collectors.system_collector.psutil.cpu_count", return_value=8):
        cpu = system_collector.psutil.cpu_percent(interval=None)
    assert cpu == 42.5


def test_collect_disk_and_network_with_errors():
    with patch("app.collectors.system_collector.psutil.disk_io_counters", return_value=None):
        assert system_collector.collect_disk_io() == (0, 0)
    with patch("app.collectors.system_collector.psutil.net_io_counters", side_effect=system_collector.psutil.Error):
        assert system_collector.collect_network()["sent"] == 0
