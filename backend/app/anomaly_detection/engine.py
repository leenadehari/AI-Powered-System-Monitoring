from collections import deque
from statistics import mean, pstdev
from sklearn.ensemble import IsolationForest


class AnomalyEngine:
    def __init__(self, history_size: int = 300):
        self.history = deque(maxlen=history_size)

    def detect(self, metric_name: str, value: float, baseline: float | None = None,
               threshold: float | None = None) -> dict | None:
        values = [item["value"] for item in self.history if item["metric"] == metric_name]
        values.append(value)
        baseline_value = baseline if baseline is not None else (mean(values) if len(values) > 1 else value)

        if threshold is not None and value >= threshold:
            return self._result(metric_name, value, threshold, "Critical" if value >= threshold * 1.25 else "High",
                                "threshold", f"{metric_name} reached {value:.2f}, above the configured threshold {threshold:.2f}.")

        if len(values) >= 8:
            deviation = pstdev(values)
            if deviation > 0:
                z_score = abs(value - mean(values)) / deviation
                if z_score >= 3:
                    return self._result(metric_name, value, baseline_value, "Medium" if z_score < 4 else "High",
                                        "rolling statistical z-score",
                                        f"{metric_name} is a statistical outlier (z-score {z_score:.2f}).")

        self.history.append({"metric": metric_name, "value": value})
        return None

    def detect_multivariate(self, row: dict) -> bool:
        features = ["cpu_percent", "memory_percent"]
        if len(self.history) < 20:
            for name in features:
                if name in row:
                    self.history.append({"metric": name, "value": float(row[name])})
            return False
        points = [[item["value"], item["value"]] for item in self.history if item["metric"] in features]
        if len(points) < 20:
            return False
        model = IsolationForest(contamination=0.05, random_state=42)
        model.fit(points)
        point = [float(row.get("cpu_percent", 0)), float(row.get("memory_percent", 0))]
        return bool(model.predict([point])[0] == -1)

    def _result(self, metric_name: str, observed: float, baseline: float,
                severity: str, method: str, explanation: str) -> dict:
        return {
            "metric_name": metric_name,
            "observed_value": round(float(observed), 2),
            "baseline_value": round(float(baseline), 2),
            "severity": severity,
            "detection_method": method,
            "explanation": explanation,
        }
