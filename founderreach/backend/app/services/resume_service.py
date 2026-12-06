"""Efficient resume parsing: extract text once, split into sections, send only a compact
slice to the LLM once per upload. Regex fallback keeps everything working without any LLM."""
import hashlib
import re
import fitz  # PyMuPDF
from pydantic import ValidationError
from app.schemas.profile import ProfileData
from app.services import llm_service

HEADS = {
    "education": r"education|academics?|qualifications?",
    "experience": r"(work |professional )?experience|employment|internships?",
    "projects": r"projects?|open[- ]source",
    "skills": r"(technical )?skills|technologies|tech stack",
}
HEAD_RE = re.compile(r"^\s*(" + "|".join(f"(?P<{k}>{v})" for k, v in HEADS.items()) + r")\s*:?\s*$", re.I)
LIMITS = {"education": 350, "experience": 700, "projects": 500, "skills": 400}

# Known vocabulary used by the regex fallback (never invents: only matches words present in the text)
LANGS = ["Python", "Go", "Golang", "Java", "JavaScript", "TypeScript", "C", "C++", "C#", "Rust", "SQL",
         "Kotlin", "Swift", "Ruby", "PHP", "Scala", "R", "Bash"]
TECH = ["PostgreSQL", "MySQL", "MongoDB", "Redis", "Docker", "Kubernetes", "AWS", "GCP", "Azure", "FastAPI",
        "Django", "Flask", "React", "Next.js", "Node.js", "Git", "Linux", "Kafka", "GraphQL", "REST",
        "TensorFlow", "PyTorch", "Pandas", "Spark", "Terraform", "gRPC", "Tailwind", "Machine Learning"]


def file_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def extract_text(data: bytes, max_pages: int = 6) -> str:
    if not data.startswith(b"%PDF"):
        raise ValueError("File is not a PDF")
    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as e:
        raise ValueError("Could not read PDF") from e
    text = "\n".join(page.get_text() for page in doc.pages(0, min(max_pages, doc.page_count)))
    doc.close()
    if len(text.strip()) < 40:
        raise ValueError("No readable text found (scanned PDF? enter your profile manually)")
    return text


def split_sections(text: str) -> dict[str, str]:
    out: dict[str, list[str]] = {"header": []}
    cur = "header"
    for line in text.splitlines():
        m = HEAD_RE.match(line)
        if m:
            cur = next(k for k in HEADS if m.group(k))
            out.setdefault(cur, [])
        elif line.strip():
            out.setdefault(cur, []).append(line.strip())
    return {k: " | ".join(v) for k, v in out.items()}


def compact(sections: dict[str, str]) -> str:
    parts = [f"NAME_LINE: {sections.get('header', '')[:80]}"]
    for k, lim in LIMITS.items():
        if sections.get(k):
            parts.append(f"{k.upper()}: {sections[k][:lim]}")
    return "\n".join(parts)  # ~2k chars max, fits the 2048-token context


def _find(words: list[str], text: str) -> list[str]:
    return [w for w in words if re.search(r"(?<![A-Za-z0-9+#.])" + re.escape(w) + r"(?![A-Za-z0-9+#])", text)]


def regex_extract(text: str, sections: dict[str, str]) -> ProfileData:
    first = next((l.strip() for l in text.splitlines() if l.strip()), "")
    name = first if 2 <= len(first.split()) <= 4 and not re.search(r"[@\d]", first) else ""
    split = lambda s: [x.strip() for x in s.split("|") if x.strip()][:8]
    return ProfileData(
        name=name,
        education=split(sections.get("education", ""))[:4],
        languages=_find(LANGS, text), skills=_find(TECH, text),
        experience=split(sections.get("experience", "")),
        projects=split(sections.get("projects", "")))


SYSTEM = ("You extract resume facts into JSON. Use ONLY text provided. If unsure, leave the field empty. "
          "Never invent anything. Return JSON with keys: name (string), education (list), skills (list), "
          "languages (list of programming languages), experience (list of short strings), "
          "projects (list of short strings), interests (list).")


def _union(a: list[str], b: list[str]) -> list[str]:
    seen, out = set(), []
    for x in a + b:
        if x.lower() not in seen:
            seen.add(x.lower()); out.append(x)
    return out


def parse_resume(data: bytes) -> tuple[ProfileData, str]:
    """Regex is the reliable base. The LLM can only ADD to it; an empty or bad LLM answer never
    removes anything (a 3B model returned empty skill lists in our own test)."""
    text = extract_text(data)
    sections = split_sections(text)
    base = regex_extract(text, sections)
    try:
        raw, provider = llm_service.generate_json(SYSTEM, compact(sections), max_tokens=500)
        llm = ProfileData.model_validate({k: raw[k] for k in ProfileData.model_fields if k in raw})
    except (llm_service.LLMUnavailable, ValidationError, AttributeError, TypeError, KeyError):
        return base, "regex"
    low = text.lower()
    merged = base.model_copy()
    # skills/languages must literally appear in the resume
    merged.skills = _union(base.skills, [s for s in llm.skills if s.lower() in low])
    merged.languages = _union(base.languages, [s for s in llm.languages if s.lower() in low])
    # free-text fields: prefer the LLM only if it returned something
    for f in ("education", "experience", "projects", "interests"):
        if getattr(llm, f):
            setattr(merged, f, getattr(llm, f))
    merged.name = base.name or llm.name
    return ProfileData.model_validate(merged.model_dump()), provider
