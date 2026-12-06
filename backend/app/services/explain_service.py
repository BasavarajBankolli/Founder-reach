"""Readable match explanation. Template first (instant, deterministic); LLM only on demand and
only if its output passes validation. Never claims anything outside the scoring evidence."""
import re
from app.services import llm_service


def template_reason(result: dict) -> str:
    good = [f["evidence"] for f in result["factors"] if f["score"] >= 0.5 and not f["unknown"]]
    parts = []
    if good:
        parts.append("Relevant because: " + "; ".join(good) + ".")
    else:
        parts.append("No strong overlap found with your profile.")
    if result["unknown"]:
        parts.append("Not enough data on: " + ", ".join(result["unknown"]).lower() + ".")
    return " ".join(parts)


SYSTEM = ("You write a 2-sentence explanation of why a startup fits a candidate. Use ONLY the evidence "
          "lines given. Do not add facts, numbers, praise or claims about the company. Plain text only.")


def llm_reason(result: dict, startup_name: str) -> tuple[str, str]:
    """Returns (text, source). Falls back to the template when the LLM is off or invalid."""
    evidence = [f"- {f['name']}: {f['evidence']}" for f in result["factors"] if not f["unknown"]]
    prompt = f"Startup: {startup_name}\nEvidence:\n" + "\n".join(evidence)
    try:
        text, provider = llm_service.generate(SYSTEM, prompt, max_tokens=120)
    except llm_service.LLMUnavailable:
        return template_reason(result), "template"
    text = " ".join(text.split())
    allowed = " ".join(evidence) + " " + startup_name
    new_numbers = set(re.findall(r"\d+", text)) - set(re.findall(r"\d+", allowed))
    if not (20 <= len(text) <= 400) or new_numbers:
        return template_reason(result), "template"
    return text, provider
