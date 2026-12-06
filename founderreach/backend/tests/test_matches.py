import pytest
from app.core.config import get_settings
from app.services import llm_service
from tests.test_profile_startups import RESUME, make_pdf, login  # noqa: F401


@pytest.fixture(autouse=True)
def llm_off(monkeypatch):
    def boom(*a, **k): raise llm_service.LLMUnavailable("off")
    monkeypatch.setattr(llm_service, "generate", boom)
    monkeypatch.setattr(llm_service, "generate_json", boom)


def seed_via_admin(client, monkeypatch):
    monkeypatch.setenv("ADMIN_EMAILS", "admin@x.com"); get_settings.cache_clear()
    login(client, "admin@x.com")
    for name, ind, loc, tech in [("PayCo", "Fintech", "Bengaluru", ["Go", "PostgreSQL"]),
                                 ("GameCo", "Gaming", "Pune", ["Unity"])]:
        sid = client.post("/startups", json={"name": name, "industry": ind, "location": loc, "tech_stack": tech,
                                             "description": f"{name} builds software", "source_url": "https://example.com/" + name}).json()["id"]
        client.post(f"/startups/{sid}/founders", json={"name": f"{name} Founder", "source_url": "https://example.com/team"})
    client.post("/auth/logout")


PROFILE = {"name": "Asha", "skills": ["PostgreSQL"], "languages": ["Go"], "industries": ["Fintech"],
           "locations": ["Bengaluru"], "career_goals": "backend"}


def test_run_requires_approved_profile(client):
    login(client)
    assert client.post("/matches/run").status_code == 400


def test_run_list_sort_and_filter(client, monkeypatch):
    seed_via_admin(client, monkeypatch)
    login(client, "u@x.com"); client.put("/profile", json=PROFILE)
    assert client.post("/matches/run").json()["count"] == 2
    items = client.get("/matches").json()["items"]
    assert items[0]["startup_name"] == "PayCo" and items[0]["score"] > items[1]["score"]
    assert all(0 <= i["score"] <= 100 and i["factors"] for i in items)
    assert len(client.get("/matches", params={"min_score": 80}).json()["items"]) == 1
    assert client.get("/matches", params={"sort": "name"}).json()["items"][0]["startup_name"] == "GameCo"
    assert client.post("/matches/run").json()["count"] == 2          # re-run does not duplicate
    assert len(client.get("/matches").json()["items"]) == 2
    get_settings.cache_clear()


def test_matches_are_private_per_user(client, monkeypatch):
    seed_via_admin(client, monkeypatch)
    login(client, "u@x.com"); client.put("/profile", json=PROFILE); client.post("/matches/run")
    client.post("/auth/logout"); login(client, "other@x.com")
    assert client.get("/matches").json()["items"] == []
    get_settings.cache_clear()


def test_explain_falls_back_to_template(client, monkeypatch):
    seed_via_admin(client, monkeypatch)
    login(client, "u@x.com"); client.put("/profile", json=PROFILE); client.post("/matches/run")
    fid = client.get("/matches").json()["items"][0]["founder_id"]
    r = client.post(f"/matches/{fid}/explain").json()
    assert r["source"] == "template" and "Relevant because" in r["explanation"]
    get_settings.cache_clear()


def test_llm_explanation_rejected_if_it_invents_numbers(monkeypatch):
    from app.services import explain_service
    result = {"factors": [{"name": "Industry interest", "evidence": "Industry 'Fintech' matches your interests",
                           "score": 1.0, "unknown": False}], "unknown": []}
    monkeypatch.setattr(llm_service, "generate", lambda *a, **k: ("This company has 500 employees and fits you well.", "ollama"))
    assert explain_service.llm_reason(result, "PayCo")[1] == "template"
    monkeypatch.setattr(llm_service, "generate", lambda *a, **k: ("Its fintech focus matches your stated industry interest.", "ollama"))
    assert explain_service.llm_reason(result, "PayCo")[1] == "ollama"


def test_save_and_unsave(client, monkeypatch):
    seed_via_admin(client, monkeypatch)
    login(client, "u@x.com")
    assert client.post("/saved/1").status_code == 201 and client.post("/saved/1").status_code == 201
    assert client.get("/saved").json()["startup_ids"] == [1]
    assert client.delete("/saved/1").status_code == 204 and client.get("/saved").json()["startup_ids"] == []
    assert client.post("/saved/999").status_code == 404
    get_settings.cache_clear()
