"""Email drafting. Facts in, validated email out. Template fallback is always available.
Every draft (LLM or template) must pass validate_email() before the user sees it."""
import json
import re
from app.services import llm_service
from app.services.resume_service import LANGS, TECH

BANNED = ["hope this email finds you well", "huge fan", "passionate about", "revolutionary", "game-changing",
          "game changer", "cutting-edge", "thrilled", "excited to", "synergy", "we met", "as we discussed",
          "mutual connection", "your recent talk", "congratulations on", "i loved your", "i admire"]
MIN_WORDS, MAX_WORDS = 80, 130
VOCAB = [t for t in LANGS + TECH if len(t) > 1]


def _clean(v):
    return None if v in (None, "", "unknown", []) else v


def build_facts(profile: dict, startup: dict, founder: dict) -> dict:
    """The ONLY information the email may use. Unknown values become None."""
    skills = (profile.get("languages") or []) + (profile.get("skills") or [])
    return {
        "candidate": {"name": profile.get("name") or "", "education": (profile.get("education") or [])[:2],
                      "skills": skills[:8], "projects": (profile.get("projects") or [])[:2],
                      "experience": (profile.get("experience") or [])[:2],
                      "career_goals": profile.get("career_goals") or "", "industries": profile.get("industries") or [],
                      "desired_roles": profile.get("desired_roles") or []},
        "startup": {"name": startup["name"], "description": _clean(startup.get("description")),
                    "industry": _clean(startup.get("industry")), "location": _clean(startup.get("location")),
                    "tech_stack": startup.get("tech_stack") or []},
        "founder": {"name": founder["name"], "first_name": founder["name"].split()[0],
                    "designation": founder.get("designation"), "background": _clean(founder.get("background"))},
    }


def _trim(text: str, n: int) -> str:
    return " ".join(text.replace("\n", " ").split()[:n]).rstrip(".,;:")


def _words(body: str) -> int:
    return len(body.split())


def template_email(facts: dict) -> tuple[str, str]:
    c, s, f = facts["candidate"], facts["startup"], facts["founder"]
    sk = c["skills"][:5]
    skills_txt = ", ".join(sk[:-1]) + f" and {sk[-1]}" if len(sk) > 1 else (sk[0] if sk else "")
    ind_match = s["industry"] and any(i.lower() in s["industry"].lower() or s["industry"].lower() in i.lower()
                                      for i in c["industries"])
    extras = [lambda: f"My experience includes: {_trim(c['experience'][0], 16)}." if c["experience"] else "",
              lambda: f"I also worked on: {_trim(c['projects'][1], 14)}." if len(c["projects"]) > 1 else "",
              lambda: f"My education: {_trim(c['education'][0], 14)}." if c["education"] else ""]

    def build(desc_n: int, proj_n: int, n_extra: int) -> str:
        p2 = f"I came across {s['name']}" + (f" and was interested in what you're building: {_trim(s['description'], desc_n)}." if s["description"] else ".")
        intro = f"I'm {c['name']}" if c["name"] else "I'm writing as a job seeker"
        if c["education"]:
            intro += f", with a background in {_trim(c['education'][0], 12)}"
        sents = [intro + "."]
        if skills_txt:
            sents.append(f"I work with {skills_txt}.")
        if c["projects"]:
            sents.append(f"Recently, I worked on: {_trim(c['projects'][0], proj_n)}.")
        if ind_match:
            sents.append(f"I'm particularly interested in {s['industry']}.")
        if c["career_goals"]:
            sents.append(f"What I'm looking for: {_trim(c['career_goals'], 18)}.")
        sents += [e() for e in extras[:n_extra] if e()]
        cta = "I'd love to learn more about your team and explore whether there might be an opportunity to contribute. Would you be open to a brief conversation?"
        sign = "Best,\n" + c["name"] if c["name"] else "Best regards"
        return f"Hi {f['first_name']},\n\n{p2}\n\n{' '.join(sents)}\n\n{cta}\n\n{sign}"

    body = ""
    for n_extra in (0, 1, 2, 3):                       # add real facts until long enough
        for desc_n, proj_n in ((22, 18), (16, 14), (10, 10), (6, 6)):   # then trim until short enough
            body = build(desc_n, proj_n, n_extra)
            if _words(body) <= MAX_WORDS:
                break
        if MIN_WORDS <= _words(body) <= MAX_WORDS:
            break
    # Sparse profiles: pad with neutral offers (never claims about the candidate or the company)
    for filler in ("I'm looking for a role where I can contribute to real product work and learn from a small team.",
                   "I'm happy to share my resume and any work samples that would be useful.",
                   "I'm flexible on timing and can work around your schedule for a short call."):
        if _words(body) >= MIN_WORDS:
            break
        body = body.replace("I'd love to learn", f"{filler} I'd love to learn", 1)
    role = c["desired_roles"][0] if c["desired_roles"] else None
    subject = f"{role} interest at {s['name']}" if role else f"Exploring opportunities at {s['name']}"
    return subject[:100], body


def validate_email(subject: str, body: str, facts: dict) -> list[str]:
    problems: list[str] = []
    n = _words(body)
    if not MIN_WORDS <= n <= MAX_WORDS:
        problems.append(f"body has {n} words (must be {MIN_WORDS}-{MAX_WORDS})")
    if not subject.strip() or len(subject) > 100:
        problems.append("subject missing or too long")
    low = body.lower()
    if facts["founder"]["first_name"].lower() not in low:
        problems.append("founder's name missing")
    if facts["startup"]["name"].lower() not in low:
        problems.append("company name missing")
    for phrase in BANNED:
        if phrase in low:
            problems.append(f"banned phrase: {phrase}")
    if re.search(r"\[[^\]]*\]", body):
        problems.append("unfilled placeholder")
    allowed = json.dumps(facts).lower()
    for term in VOCAB:
        if re.search(r"(?<![A-Za-z0-9+#.])" + re.escape(term) + r"(?![A-Za-z0-9+#])", body) and term.lower() not in allowed:
            problems.append(f"mentions '{term}' which is not in the provided facts")
    for num in set(re.findall(r"\d+", body)) - set(re.findall(r"\d+", allowed)):
        problems.append(f"number '{num}' not in the provided facts")
    return problems


SYSTEM = ("You write short, honest cold emails from a job seeker to a startup founder. Use ONLY the facts in the "
          "JSON. Never invent achievements, numbers, connections, skills or technologies. Body must be 80-130 words: "
          "greeting by first name, one sentence about the company using only its given description, the candidate's "
          "relevant skills or project, a clear ask for a brief conversation, then the candidate's name. No flattery, "
          "no clichés. Return JSON with keys subject and body.")


def generate_email(facts: dict) -> dict:
    """Returns {subject, body, source, notes}. Never raises for LLM problems."""
    notes: list[str] = []
    attempts = 2 if llm_service.active_provider() == "groq" else 1   # local CPU model: one try only
    prompt = json.dumps(facts)
    for _ in range(attempts):
        try:
            raw, provider = llm_service.generate_json(SYSTEM, prompt, max_tokens=350)
        except llm_service.LLMUnavailable as e:
            notes.append(f"AI model unavailable ({e}); used template")
            break
        subject, body = str(raw.get("subject", "")).strip(), str(raw.get("body", "")).strip()
        problems = validate_email(subject, body, facts)
        if not problems:
            return {"subject": subject, "body": body, "source": provider, "notes": notes}
        notes.append("AI draft rejected: " + "; ".join(problems))
        prompt = json.dumps(facts) + "\nFix these problems in your previous draft: " + "; ".join(problems)
    subject, body = template_email(facts)
    c = facts["candidate"]
    if sum(bool(c[k]) for k in ("skills", "projects", "experience", "education")) < 2:
        notes.append("Your profile has little detail, so this draft is generic. Add skills, projects or experience to personalise it.")
    return {"subject": subject, "body": body, "source": "template", "notes": notes}
