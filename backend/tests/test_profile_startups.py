import fitz
import pytest
from app.core.config import get_settings
from app.services import llm_service, resume_service

RESUME = """Asha Rao
Bengaluru
Education
B.E. Information Science and Engineering, 2026
Skills
Python, Go, PostgreSQL, Docker, Git
Projects
Ledger service in Go with PostgreSQL
Experience
Backend Intern at ExampleCorp
"""


def make_pdf(text=RESUME) -> bytes:
    d = fitz.open(); p = d.new_page(); p.insert_text((50, 60), text, fontsize=10)
    b = d.tobytes(); d.close(); return b


def login(c, email="u@x.com"):
    c.post("/auth/signup", json={"email": email, "password": "password123"})


@pytest.fixture(autouse=True)
def no_llm(monkeypatch):
    def boom(*a, **k): raise llm_service.LLMUnavailable("off")
    monkeypatch.setattr(llm_service, "generate_json", boom)


def test_regex_fallback_extracts_only_present_terms():
    prof, method = resume_service.parse_resume(make_pdf())
    assert method == "regex"
    assert "Python" in prof.languages and "Go" in prof.languages
    assert "PostgreSQL" in prof.skills and "Docker" in prof.skills
    assert "Kubernetes" not in prof.skills and "Rust" not in prof.languages


def test_llm_output_is_filtered_against_resume_text(monkeypatch):
    monkeypatch.setattr(llm_service, "generate_json",
                        lambda *a, **k: ({"skills": ["Docker", "Kubernetes"], "languages": ["Go", "Rust"], "name": "Asha Rao"}, "ollama"))
    prof, method = resume_service.parse_resume(make_pdf())
    assert method == "ollama" and "Kubernetes" not in prof.skills and "Rust" not in prof.languages


def test_upload_rules(client):
    login(client)
    assert client.post("/profile/parse", files={"file": ("a.txt", b"hello", "text/plain")}).status_code == 415
    assert client.post("/profile/parse", files={"file": ("a.pdf", b"not a pdf at all, just text", "application/pdf")}).status_code == 422
    big = b"%PDF" + b"0" * (get_settings().max_upload_bytes + 10)
    assert client.post("/profile/parse", files={"file": ("a.pdf", big, "application/pdf")}).status_code == 413
    ok = client.post("/profile/parse", files={"file": ("a.pdf", make_pdf(), "application/pdf")})
    assert ok.status_code == 200 and ok.json()["needs_review"] is True


def test_parse_requires_auth_and_does_not_save(client):
    assert client.post("/profile/parse", files={"file": ("a.pdf", make_pdf(), "application/pdf")}).status_code == 401
    login(client)
    client.post("/profile/parse", files={"file": ("a.pdf", make_pdf(), "application/pdf")})
    assert client.get("/profile").json()["approved"] is False


def test_save_profile_validation_and_dedupe(client):
    login(client)
    r = client.put("/profile", json={"name": "Asha", "skills": ["Docker", "docker", " "], "languages": ["Go"]})
    assert r.status_code == 200 and r.json()["profile"]["skills"] == ["Docker"]
    assert client.get("/profile").json()["approved"] is True
    assert client.put("/profile", json={"career_goals": "x" * 700}).status_code == 422


STARTUP = {"name": "TestCo", "industry": "Fintech", "location": "Bengaluru", "source_url": "https://example.com/about",
           "tech_stack": ["Go"]}


def test_startup_crud_admin_only(client, monkeypatch):
    monkeypatch.setenv("ADMIN_EMAILS", "admin@x.com"); get_settings.cache_clear()
    login(client, "user@x.com")
    assert client.post("/startups", json=STARTUP).status_code == 403
    client.post("/auth/logout"); login(client, "admin@x.com")
    r = client.post("/startups", json=STARTUP); assert r.status_code == 201
    sid = r.json()["id"]
    assert client.post("/startups", json=STARTUP).status_code == 409
    assert client.post("/startups", json={**STARTUP, "name": "NoSrc", "source_url": ""}).status_code == 422
    assert client.put(f"/startups/{sid}", json={**STARTUP, "stage": "Seed"}).json()["stage"] == "Seed"
    assert client.get("/startups", params={"industry": "Fintech"}).json()["total"] == 1
    assert client.get("/startups", params={"skill": "go"}).json()["total"] == 1
    assert client.get("/startups", params={"q": "zzz"}).json()["total"] == 0
    assert client.delete(f"/startups/{sid}").status_code == 204
    assert client.get(f"/startups/{sid}").status_code == 404
    get_settings.cache_clear()


def test_founder_crud_and_email_status_constraint(client, monkeypatch):
    monkeypatch.setenv("ADMIN_EMAILS", "admin@x.com"); get_settings.cache_clear()
    login(client, "admin@x.com")
    sid = client.post("/startups", json=STARTUP).json()["id"]
    f = {"name": "Jane Doe", "source_url": "https://example.com/team"}
    r = client.post(f"/startups/{sid}/founders", json=f); assert r.status_code == 201
    fid = r.json()["id"]
    assert r.json()["public_email"] == "unknown" and r.json()["email_status"] == "unknown"
    assert client.put(f"/founders/{fid}", json={**f, "email_status": "definitely"}).status_code == 422
    assert client.get(f"/founders/{fid}").json()["startup"]["name"] == "TestCo"
    assert client.delete(f"/founders/{fid}").status_code == 204
    get_settings.cache_clear()


def test_empty_llm_answer_never_erases_regex_results(monkeypatch):
    """Regression from our own Ollama test: the 3B model returned empty skill lists."""
    monkeypatch.setattr(llm_service, "generate_json", lambda *a, **k: ({"skills": [], "languages": []}, "ollama"))
    prof, method = resume_service.parse_resume(make_pdf())
    assert method == "ollama" and "Python" in prof.languages and "Docker" in prof.skills


def test_saving_profile_twice_with_same_skills_works(client):
    """Regression: the second save crashed (500) because new skill rows were inserted before old ones were deleted."""
    login(client)
    body = {"name": "A", "skills": ["Docker", "Git"], "languages": ["Python", "Go"]}
    assert client.put("/profile", json=body).status_code == 200
    assert client.put("/profile", json=body).status_code == 200
    r = client.put("/profile", json={**body, "skills": ["Docker"], "languages": []})
    assert r.status_code == 200 and r.json()["profile"]["skills"] == ["Docker"]
    assert client.get("/profile").json()["profile"]["languages"] == []


def test_server_errors_are_json_with_cors_headers(client, monkeypatch):
    from app.api.routes import profile as prof
    monkeypatch.setattr(prof, "ProfileData", None)   # force an unexpected crash inside a route
    from fastapi.testclient import TestClient
    from app.main import app
    c = TestClient(app, raise_server_exceptions=False)
    login(c)
    r = c.get("/profile", headers={"Origin": "http://localhost:3000"})
    assert r.status_code == 500 and "Internal server error" in r.json()["detail"]
    assert r.headers.get("access-control-allow-origin") == "http://localhost:3000"
