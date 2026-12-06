"""The 11-step user journey from the assignment, end to end through the real API."""
from app.core.config import get_settings
from app.services import llm_service
from tests.test_profile_startups import make_pdf


def test_full_user_workflow(client, monkeypatch, tmp_path):
    def off(*a, **k): raise llm_service.LLMUnavailable("off")
    monkeypatch.setattr(llm_service, "generate_json", off); monkeypatch.setattr(llm_service, "generate", off)
    monkeypatch.setenv("ADMIN_EMAILS", "admin@x.com"); monkeypatch.setenv("OUTBOX_DIR", str(tmp_path)); get_settings.cache_clear()
    # database: admin loads the sample startups
    client.post("/auth/signup", json={"email": "admin@x.com", "password": "password123"})
    for n, ind, tech in [("PayCo", "Fintech", ["Go", "PostgreSQL"]), ("GameCo", "Gaming", ["Unity"])]:
        sid = client.post("/startups", json={"name": n, "industry": ind, "location": "Bengaluru", "tech_stack": tech,
                          "description": f"{n} builds backend software", "source_url": "https://example.com/" + n}).json()["id"]
        client.post(f"/startups/{sid}/founders", json={"name": f"{n} Founder", "source_url": "https://example.com/team"})
    client.post("/auth/logout")
    # 1. sign up
    assert client.post("/auth/signup", json={"email": "asha@x.com", "password": "password123", "name": "Asha Rao"}).status_code == 201
    # 2-3. upload resume, information is extracted
    parsed = client.post("/profile/parse", files={"file": ("cv.pdf", make_pdf(), "application/pdf")}).json()
    assert "Go" in parsed["profile"]["languages"] and parsed["needs_review"]
    # 4. user reviews, adds preferences and approves
    prof = {**parsed["profile"], "industries": ["Fintech"], "locations": ["Bengaluru"], "desired_roles": ["Backend Engineer"]}
    assert client.put("/profile", json=prof).json()["approved"]
    # 5. discover startups
    assert client.get("/startups", params={"industry": "Fintech"}).json()["total"] == 1
    # 6. matching scores
    assert client.post("/matches/run").json()["count"] == 2
    top = client.get("/matches").json()["items"][0]
    assert top["startup_name"] == "PayCo" and 0 <= top["score"] <= 100
    # 7. founder profile
    f = client.get(f"/founders/{top['founder_id']}").json()
    assert f["name"] == "PayCo Founder" and f["sources"] and f["startup"]["name"] == "PayCo"
    # 8. email generated
    d = client.post("/emails/generate", json={"founder_id": f["id"]}).json()
    assert 80 <= d["word_count"] <= 130 and "PayCo" in d["body"]
    # 9. edit and save
    edited = client.put(f"/emails/{d['id']}", json={"subject": "Backend roles at PayCo", "body": d["body"] + "\nThanks for your time."}).json()
    assert edited["subject"] == "Backend roles at PayCo"
    # 10. test send to themselves only
    s = client.post(f"/emails/{d['id']}/test-send").json()
    assert s["sent_to"] == "asha@x.com" and s["status"] == "test_sent"
    # 11. tracker records the activity
    row = client.get("/emails").json()["items"][0]
    assert row["status"] == "test_sent" and row["founder_name"] == "PayCo Founder"
    assert [e["kind"] for e in client.get(f"/emails/{d['id']}").json()["events"]] == ["generated", "edited", "test_sent"]
    assert client.get("/outreach/stats").json()["by_status"]["test_sent"] == 1
