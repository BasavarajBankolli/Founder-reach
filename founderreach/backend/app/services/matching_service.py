"""Deterministic weighted matching. No LLM involved in scoring.
Unknown data scores neutral (0.5) and is flagged, never filled in."""
import re
from dataclasses import dataclass, asdict
from app.core.config import get_settings

NEUTRAL = 0.5
STOP = {"and", "the", "for", "with", "that", "this", "are", "our", "you", "your", "from", "into",
        "using", "built", "build", "company", "platform", "unknown", "software", "based"}


def tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9+#.]{2,}", (text or "").lower()) if t not in STOP}


def _unknown(v) -> bool:
    return v in (None, "", "unknown", [], {})


@dataclass
class Factor:
    name: str
    weight: float
    score: float          # 0..1
    evidence: str
    unknown: bool = False


def get_weights() -> dict[str, float]:
    s = get_settings()
    w = {"skills": s.weight_skills, "industry": s.weight_industry, "experience": s.weight_experience,
         "location": s.weight_location, "goals": s.weight_goals}
    total = sum(w.values())
    if total <= 0:
        raise ValueError("weights must sum to a positive number")
    return {k: v / total for k, v in w.items()}  # normalised so the total is always 100%


def _skills(profile: dict, startup: dict, w: float) -> Factor:
    cand = {s.lower() for s in profile.get("skills", []) + profile.get("languages", [])}
    tech = {t.lower() for t in startup.get("tech_stack") or []}
    if not cand:
        return Factor("Technical skills", w, NEUTRAL, "No skills on your profile", True)
    if not tech:
        # fall back to description keywords, clearly labelled
        desc = tokens(startup.get("description", ""))
        hit = sorted(c for c in cand if c in desc)
        if _unknown(startup.get("description")):
            return Factor("Technical skills", w, NEUTRAL, "Startup tech stack and description unknown", True)
        return Factor("Technical skills", w, min(1.0, len(hit) / 3) if hit else 0.0,
                      f"Mentioned in description: {', '.join(hit)}" if hit else "No skill overlap in description")
    hit = sorted(cand & tech)
    return Factor("Technical skills", w, min(1.0, len(hit) / min(len(tech), 4)),
                  f"Shared technologies: {', '.join(hit)}" if hit else "No shared technologies")


def _industry(profile: dict, startup: dict, w: float) -> Factor:
    prefs = [i.lower() for i in profile.get("industries", [])]
    ind = (startup.get("industry") or "").lower()
    if not prefs:
        return Factor("Industry interest", w, NEUTRAL, "No industry preference set", True)
    if _unknown(ind):
        return Factor("Industry interest", w, NEUTRAL, "Startup industry unknown", True)
    ok = any(p in ind or ind in p for p in prefs)
    return Factor("Industry interest", w, 1.0 if ok else 0.0,
                  f"Industry '{startup['industry']}' matches your interests" if ok
                  else f"Industry '{startup['industry']}' is not in your preferences")


def _experience(profile: dict, startup: dict, w: float) -> Factor:
    exp_text = " ".join(profile.get("experience", []) + profile.get("projects", []) + profile.get("interests", []))
    desc = f"{startup.get('description', '')} {startup.get('industry', '')}"
    if not exp_text.strip():
        return Factor("Experience relevance", w, NEUTRAL, "No experience or projects on profile", True)
    if _unknown(startup.get("description")):
        return Factor("Experience relevance", w, NEUTRAL, "Startup description unknown", True)
    common = sorted(tokens(exp_text) & tokens(desc))
    return Factor("Experience relevance", w, min(1.0, len(common) / 4),
                  f"Overlapping terms: {', '.join(common[:6])}" if common else "No overlapping terms found")


def _location(profile: dict, startup: dict, w: float) -> Factor:
    prefs = [l.lower() for l in profile.get("locations", [])]
    loc = (startup.get("location") or "").lower()
    if not prefs:
        return Factor("Location", w, NEUTRAL, "No location preference set", True)
    if _unknown(loc):
        return Factor("Location", w, NEUTRAL, "Startup location unknown", True)
    ok = any(p in loc or loc in p or p == "remote" and "remote" in loc for p in prefs)
    return Factor("Location", w, 1.0 if ok else 0.0,
                  f"Based in {startup['location']}" + (" (preferred)" if ok else " (not preferred)"))


def _goals(profile: dict, startup: dict, w: float) -> Factor:
    goal_text = " ".join(profile.get("desired_roles", [])) + " " + profile.get("career_goals", "")
    desc = f"{startup.get('description', '')} {startup.get('industry', '')} {' '.join(startup.get('tech_stack') or [])}"
    if not goal_text.strip():
        return Factor("Career goals", w, NEUTRAL, "No career goals set", True)
    if _unknown(startup.get("description")):
        return Factor("Career goals", w, NEUTRAL, "Startup description unknown", True)
    common = sorted(tokens(goal_text) & tokens(desc))
    return Factor("Career goals", w, min(1.0, len(common) / 3),
                  f"Goal terms found: {', '.join(common[:5])}" if common else "No goal terms found in startup info")


def score_match(profile: dict, startup: dict, weights: dict[str, float] | None = None) -> dict:
    w = weights or get_weights()
    factors = [_skills(profile, startup, w["skills"]), _industry(profile, startup, w["industry"]),
               _experience(profile, startup, w["experience"]), _location(profile, startup, w["location"]),
               _goals(profile, startup, w["goals"])]
    total = round(sum(f.weight * f.score for f in factors) * 100, 1)
    total = max(0.0, min(100.0, total))
    return {"score": total, "factors": [asdict(f) for f in factors],
            "unknown": [f.name for f in factors if f.unknown]}
