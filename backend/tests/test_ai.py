import asyncio
from types import SimpleNamespace
from app.ai.diagnostics import DiagnosticService, sanitize_context


def test_context_sanitizes_secrets():
    text = "password=abc api_key=123 10.0.0.1"
    sanitized = sanitize_context(text)
    assert "abc" not in sanitized
    assert "123" not in sanitized
    assert "10.0.0.1" not in sanitized


def test_unconfigured_provider_is_unavailable():
    service = DiagnosticService(SimpleNamespace(
        llm_api_key="", llm_provider="", llm_model="", llm_base_url="", llm_timeout_seconds=30
    ))
    result = asyncio.run(service.diagnose("What is wrong?", {"cpu_percent": 50}))
    assert result["provider_status"] == "unavailable"
