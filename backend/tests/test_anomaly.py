from app.anomaly_detection.engine import AnomalyEngine


def test_threshold_anomaly():
    engine = AnomalyEngine()
    result = engine.detect("cpu_percent", 96.0, threshold=85.0)
    assert result is not None
    assert result["severity"] in ("High", "Critical")
    assert result["detection_method"] == "threshold"


def test_normal_value_no_threshold():
    engine = AnomalyEngine()
    assert engine.detect("cpu_percent", 22.0, threshold=85.0) is None
