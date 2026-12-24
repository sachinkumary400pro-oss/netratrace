"""Local Ollama LLM integration with graceful deterministic fallback.
Never sends confidential complaint data to external cloud AI APIs.
"""

from __future__ import annotations

from typing import Any
import httpx
from app.core.config import settings


def check_ollama_health(base_url: str | None = None) -> dict[str, Any]:
    url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
    if not settings.OLLAMA_ENABLED:
        return {"available": False, "reason": "disabled_by_config", "base_url": url, "models": []}
    try:
        with httpx.Client(timeout=2.5) as client:
            resp = client.get(f"{url}/api/tags")
            if resp.status_code == 200:
                data = resp.json()
                models = [m.get("name", "") for m in data.get("models", [])]
                return {"available": True, "reason": "ok", "base_url": url, "models": models}
            return {"available": False, "reason": f"http_{resp.status_code}", "base_url": url, "models": []}
    except Exception:
        return {"available": False, "reason": "unreachable_local_service", "base_url": url, "models": []}


def generate_local_summary(
    prompt: str,
    fallback_text: str,
    model: str | None = None,
    base_url: str | None = None,
    use_ollama: bool = True,
) -> tuple[str, str, str]:
    """Returns (text, provider, model_used)."""
    if not use_ollama or not settings.OLLAMA_ENABLED:
        return fallback_text, "fallback_local", "rule-synthesizer-v1"

    url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
    chosen_model = model or settings.OLLAMA_MODEL
    try:
        with httpx.Client(timeout=settings.OLLAMA_TIMEOUT_SECONDS) as client:
            resp = client.post(
                f"{url}/api/generate",
                json={
                    "model": chosen_model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.2, "num_predict": 320},
                },
            )
            if resp.status_code == 200:
                data = resp.json()
                text = (data.get("response") or "").strip()
                if text:
                    return text, "ollama", chosen_model
    except Exception:
        pass
    return fallback_text, "fallback_local", "rule-synthesizer-v1"
