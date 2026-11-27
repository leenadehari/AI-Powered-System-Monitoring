import re
from datetime import datetime
from langchain_core.messages import HumanMessage, SystemMessage


SENSITIVE_PATTERNS = [
    re.compile(r"(?i)(api[_-]?key|password|secret|token|authorization)\s*[:=]\s*\S+"),
    re.compile(r"(?i)\b(?:\d{1,3}\.){3}\d{1,3}\b"),
]


def sanitize_context(value: str) -> str:
    sanitized = value
    for pattern in SENSITIVE_PATTERNS:
        sanitized = pattern.sub("[REDACTED]", sanitized)
    return sanitized[:5000]


class DiagnosticService:
    def __init__(self, settings):
        self.settings = settings
        self.model = None
        if settings.llm_api_key:
            try:
                if settings.llm_provider.lower() in ("openai", "openai-compatible"):
                    from langchain_openai import ChatOpenAI
                    kwargs = {
                        "api_key": settings.llm_api_key,
                        "model": settings.llm_model or "gpt-4o-mini",
                        "timeout": settings.llm_timeout_seconds,
                    }
                    if settings.llm_base_url:
                        kwargs["base_url"] = settings.llm_base_url
                    self.model = ChatOpenAI(**kwargs)
                elif settings.llm_provider.lower() == "gemini":
                    from langchain_google_genai import ChatGoogleGenerativeAI
                    self.model = ChatGoogleGenerativeAI(
                        google_api_key=settings.llm_api_key,
                        model=settings.llm_model or "gemini-1.5-flash",
                        timeout=settings.llm_timeout_seconds,
                    )
            except Exception:
                self.model = None

    async def diagnose(self, question: str, context: dict) -> dict:
        if self.model is None:
            return self.unavailable_response(
                "An LLM provider is not configured. Set LLM_PROVIDER and LLM_API_KEY to enable AI diagnostics."
            )
        safe_context = sanitize_context(str(context))
        safe_question = sanitize_context(question)
        system = """You are a system reliability diagnostics assistant.
Use only the supplied context as evidence. Clearly distinguish detected facts from possible causes.
Do not invent metrics, execute commands, or request unrestricted secrets.
Return concise sections: Problem summary, Evidence, Identified metrics, Possible root causes,
Severity, Recommended investigation steps, Suggested troubleshooting actions.
Do not recommend running shell commands that could change system state."""
        try:
            result = await self.model.ainvoke([
                SystemMessage(content=system),
                HumanMessage(content=f"Question: {safe_question}\n\nSanitized system context:\n{safe_context}")
            ])
            text = str(result.content)
            return {
                "problem_summary": text[:500],
                "evidence": ["The provider response was generated from sanitized current, historical, and anomaly context."],
                "identified_metrics": context.get("identified_metrics", []),
                "possible_root_causes": ["See the provider analysis in the problem summary and evidence."],
                "severity": context.get("severity", "Medium"),
                "recommendations": [text],
                "troubleshooting_actions": ["Review the evidence and recommendations before taking operational action."],
                "provider_status": "connected",
            }
        except Exception as exc:
            detail = "LLM request failed or timed out."
            if "429" in str(exc):
                detail = "LLM provider rate limit reached."
            return self.unavailable_response(detail)

    def unavailable_response(self, detail: str) -> dict:
        return {
            "problem_summary": detail,
            "evidence": [],
            "identified_metrics": [],
            "possible_root_causes": [],
            "severity": "Unknown",
            "recommendations": ["Configure a supported LLM provider or check provider credentials and network access."],
            "troubleshooting_actions": [],
            "provider_status": "unavailable",
        }
