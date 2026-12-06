import smtplib
import pytest
from app.services import email_gen_service as eg, email_service, llm_service
from app.core.config import get_settings
from tests.test_profile_startups import login
from tests.test_matches import seed_via_admin, PROFILE

STARTUP = {"name": "PayCo", "description": "Backend payments infrastructure for businesses", "industry": "Fintech",
           "location": "Bengaluru", "tech_stack": ["Go", "PostgreSQL"]}
FOUNDER = {"name": "Jane Doe", "designation": "Founder", "background": "unknown"}
FULL = {"name": "Asha Rao", "education": ["B.E. Information Science and Engineering"], "languages": ["Go", "Python"],
        "skills": ["PostgreSQL", "Docker"], "projects": ["Ledger service in Go with PostgreSQL"],
        "experience": ["Backend intern at ExampleCorp"], "industries": ["Fintech"], "career_goals": "backend engineering role",
        "desired_roles": ["Backend Engineer"]}
MINIMAL = {"name": "Sam"}


@pytest.fixture(autouse=True)
def llm_off(monkeypatch):
    def boom(*a, **k): raise llm_service.LLMUnavailable("off")
    monkeypatch.setattr(llm_service, "generate_json", boom)
    monkeypatch.setattr(llm_service, "generate", boom)


@pytest.mark.parametrize("profile", [FULL, MINIMAL, {}, {**FULL, "projects": ["x " * 80], "career_goals": "y " * 80}])
def test_template_always_passes_validation(profile):
    facts = eg.build_facts(profile, STARTUP, FOUNDER)
    subject, body = eg.template_email(facts)
    assert eg.validate_email(subject, body, facts) == [], body
    assert eg.MIN_WORDS <= len(body.split()) <= eg.MAX_WORDS


def test_template_does_not_invent_skills():
    facts = eg.build_facts(FULL, {**STARTUP, "description": "unknown"}, FOUNDER)
    _, body = eg.template_email(facts)
    assert "Rust" not in body and "Kubernetes" not in body and "unknown" not in body.lower()


def test_validator_catches_problems():
    facts = eg.build_facts(FULL, STARTUP, FOUNDER)
    _, good = eg.template_email(facts)
    assert eg.validate_email("Hi", "Hi Jane, PayCo. Short.", facts)                           # too short
    assert any("company" in p for p in eg.validate_email("S", good.replace("PayCo", "Acme"), facts))
    assert any("banned" in p for p in eg.validate_email("S", good + " I'm passionate about this.", facts))
    assert any("Rust" in p for p in eg.validate_email("S", good.replace("Go and", "Rust and", 1) + " I know Rust.", facts))
    assert any("999" in p for p in eg.validate_email("S", good + " I built 999 services.", facts))
    assert any("placeholder" in p for p in eg.validate_email("S", good + " [Company]", facts))


def test_llm_valid_output_used_and_invalid_falls_back(monkeypatch):
    facts = eg.build_facts(FULL, STARTUP, FOUNDER)
    _, good = eg.template_email(facts)
    monkeypatch.setattr(llm_service, "generate_json", lambda *a, **k: ({"subject": "Hello PayCo", "body": good}, "ollama"))
    assert eg.generate_email(facts)["source"] == "ollama"
    monkeypatch.setattr(llm_service, "generate_json", lambda *a, **k: ({"subject": "S", "body": "too short"}, "ollama"))
    r = eg.generate_email(facts)
    assert r["source"] == "template" and any("rejected" in n for n in r["notes"])


def _ready(client, monkeypatch):
    seed_via_admin(client, monkeypatch)
    login(client, "u@x.com"); client.put("/profile", json=PROFILE)
    client.post("/matches/run")
    return client.get("/matches").json()["items"][0]["founder_id"]


def test_generate_requires_profile_and_valid_founder(client):
    login(client)
    assert client.post("/emails/generate", json={"founder_id": 1}).status_code == 400
    client.put("/profile", json={"name": "A"})
    assert client.post("/emails/generate", json={"founder_id": 999}).status_code == 404


def test_generate_edit_regenerate_and_privacy(client, monkeypatch):
    fid = _ready(client, monkeypatch)
    d = client.post("/emails/generate", json={"founder_id": fid}).json()
    assert d["status"] == "drafted" and d["generated_by"] == "template" and 80 <= d["word_count"] <= 130
    e = client.put(f"/emails/{d['id']}", json={"subject": "New subject", "body": "Edited body"}).json()
    assert e["subject"] == "New subject"
    assert client.put(f"/emails/{d['id']}", json={"subject": "", "body": "x"}).status_code == 422
    r = client.post("/emails/generate", json={"founder_id": fid, "draft_id": d["id"]}).json()
    assert r["id"] == d["id"] and r["body"] != "Edited body"
    kinds = [x["kind"] for x in client.get(f"/emails/{d['id']}").json()["events"]]
    assert kinds == ["generated", "edited", "regenerated"]
    client.post("/auth/logout"); login(client, "other@x.com")
    assert client.get(f"/emails/{d['id']}").status_code == 404
    assert client.put(f"/emails/{d['id']}", json={"subject": "x", "body": "y"}).status_code == 404
    assert client.post(f"/emails/{d['id']}/test-send").status_code == 404


class FakeSMTP:
    sent = []
    fail = False
    def __init__(self, *a, **k): pass
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def starttls(self): pass
    def login(self, *a): pass
    def send_message(self, msg):
        if FakeSMTP.fail: raise smtplib.SMTPAuthenticationError(535, b"bad")
        FakeSMTP.sent.append(msg)


def test_test_send_recipient_is_always_the_user(client, monkeypatch):
    monkeypatch.setenv("SMTP_USER", "me@gmail.com"); monkeypatch.setenv("SMTP_APP_PASSWORD", "x")
    get_settings.cache_clear()
    FakeSMTP.sent, FakeSMTP.fail = [], False
    monkeypatch.setattr(email_service.smtplib, "SMTP", FakeSMTP)
    fid = _ready(client, monkeypatch)
    get_settings.cache_clear()
    d = client.post("/emails/generate", json={"founder_id": fid}).json()
    # attempted bypasses: query param, JSON body, header. None may change the recipient.
    r = client.post(f"/emails/{d['id']}/test-send?to=founder@evil.com&recipient=founder@evil.com",
                    json={"to": "founder@evil.com", "recipient": "founder@evil.com"}, headers={"X-To": "founder@evil.com"})
    assert r.status_code == 200 and r.json()["sent_to"] == "u@x.com" and r.json()["mode"] == "smtp"
    assert len(FakeSMTP.sent) == 1 and FakeSMTP.sent[0]["To"] == "u@x.com"
    assert "founder@evil.com" not in str(FakeSMTP.sent[0])
    assert client.get(f"/emails/{d['id']}").json()["status"] == "test_sent"


def test_smtp_failure_is_handled_and_logged(client, monkeypatch):
    monkeypatch.setenv("SMTP_USER", "me@gmail.com"); monkeypatch.setenv("SMTP_APP_PASSWORD", "x")
    get_settings.cache_clear()
    FakeSMTP.fail = True
    monkeypatch.setattr(email_service.smtplib, "SMTP", FakeSMTP)
    fid = _ready(client, monkeypatch); get_settings.cache_clear()
    d = client.post("/emails/generate", json={"founder_id": fid}).json()
    r = client.post(f"/emails/{d['id']}/test-send")
    assert r.status_code == 502 and "SMTPAuthenticationError" in r.json()["detail"]
    got = client.get(f"/emails/{d['id']}").json()
    assert got["status"] == "drafted" and got["events"][-1]["kind"] == "test_send_failed"
    FakeSMTP.fail = False


def test_local_outbox_mode_when_smtp_not_configured(client, monkeypatch, tmp_path):
    monkeypatch.setenv("OUTBOX_DIR", str(tmp_path)); get_settings.cache_clear()
    fid = _ready(client, monkeypatch); get_settings.cache_clear()
    d = client.post("/emails/generate", json={"founder_id": fid}).json()
    r = client.post(f"/emails/{d['id']}/test-send").json()
    assert r["mode"] == "local" and r["sent_to"] == "u@x.com"
    files = list(tmp_path.glob("*.eml")); assert len(files) == 1
    text = files[0].read_text(); assert "To: u@x.com" in text and "NOT sent to" in text


def test_blocked_if_user_email_equals_a_founder_email(client, monkeypatch):
    monkeypatch.setenv("ADMIN_EMAILS", "admin@x.com"); get_settings.cache_clear()
    login(client, "admin@x.com")
    sid = client.post("/startups", json={"name": "S", "source_url": "https://example.com/s"}).json()["id"]
    fid = client.post(f"/startups/{sid}/founders", json={"name": "Jo Bee", "source_url": "https://example.com/t",
                      "public_email": "admin@x.com", "email_status": "published"}).json()["id"]
    client.put("/profile", json=PROFILE)
    d = client.post("/emails/generate", json={"founder_id": fid}).json()
    assert client.post(f"/emails/{d['id']}/test-send").status_code == 403


def test_tracker_status_filters_and_stats(client, monkeypatch, tmp_path):
    monkeypatch.setenv("OUTBOX_DIR", str(tmp_path)); get_settings.cache_clear()
    fid = _ready(client, monkeypatch); get_settings.cache_clear()
    a = client.post("/emails/generate", json={"founder_id": fid}).json()
    b = client.post("/emails/generate", json={"founder_id": fid}).json()
    client.post(f"/emails/{a['id']}/test-send")
    assert client.patch(f"/emails/{a['id']}/status", json={"status": "contacted"}).json()["status"] == "contacted"
    assert client.patch(f"/emails/{a['id']}/status", json={"status": "test_sent"}).status_code == 422   # cannot fake a send
    assert client.patch(f"/emails/{b['id']}/status", json={"status": "bogus"}).status_code == 422
    client.patch(f"/emails/{b['id']}/status", json={"status": "replied"})
    assert [i["id"] for i in client.get("/emails", params={"status": "replied"}).json()["items"]] == [b["id"]]
    assert len(client.get("/emails", params={"q": "payco"}).json()["items"]) == 2
    assert client.get("/emails", params={"q": "zzz"}).json()["items"] == []
    st = client.get("/outreach/stats").json()
    assert st["total"] == 2 and st["test_sends"] == 1 and st["by_status"]["contacted"] == 1 and st["by_status"]["replied"] == 1
