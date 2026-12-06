"""Provider-agnostic LLM layer. Callers MUST handle LLMUnavailable with a template fallback."""
import json
import httpx
from app.core.config import get_settings


class LLMUnavailable(Exception):
    pass


def active_provider() -> str:
    s = get_settings()
    if s.llm_provider == "groq" and s.groq_api_key and s.groq_model:
        return "groq"
    if s.llm_provider == "ollama":
        return "ollama"
    if s.llm_provider == "none":
        return "none"
    return "none"


def ollama_available() -> bool:
    s = get_settings()
    try:
        r = httpx.get(f"{s.ollama_base_url}/api/tags", timeout=3)
        names = [m["name"] for m in r.json().get("models", [])]
        return any(n.startswith(s.ollama_model) for n in names)
    except Exception:
        return False


def generate(system: str, user: str, json_mode: bool = False, max_tokens: int = 400) -> tuple[str, str]:
    """Returns (text, provider_used). Raises LLMUnavailable."""
    s = get_settings()
    provider = active_provider()
    try:
        if provider == "groq":
            r = httpx.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {s.groq_api_key}"},
                json={"model": s.groq_model, "temperature": s.llm_temperature, "max_tokens": max_tokens,
                      "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                      **({"response_format": {"type": "json_object"}} if json_mode else {})},
                timeout=s.llm_timeout_seconds)
            if r.status_code == 429:
                raise LLMUnavailable("Groq rate limit reached")
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"], "groq"
        if provider == "ollama":
            r = httpx.post(
                f"{s.ollama_base_url}/api/chat",
                json={"model": s.ollama_model, "stream": False,
                      **({"format": "json"} if json_mode else {}),
                      "options": {"num_ctx": s.ollama_num_ctx, "temperature": s.llm_temperature,
                                  "num_predict": max_tokens},
                      "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]},
                timeout=s.llm_timeout_seconds)
            r.raise_for_status()
            return r.json()["message"]["content"], "ollama"
    except LLMUnavailable:
        raise
    except Exception as e:  # network, timeout, bad status
        raise LLMUnavailable(str(e)) from e
    raise LLMUnavailable("LLM disabled (LLM_PROVIDER=none)")


def generate_json(system: str, user: str, max_tokens: int = 500) -> tuple[dict, str]:
    text, provider = generate(system, user, json_mode=True, max_tokens=max_tokens)
    try:
        return json.loads(text), provider
    except json.JSONDecodeError as e:
        raise LLMUnavailable("model returned invalid JSON") from e
