import pytest
from app.services.matching_service import get_weights, score_match

PROFILE = {"skills": ["PostgreSQL", "Docker"], "languages": ["Python", "Go"],
           "experience": ["Built backend ledger service for payments"], "projects": ["open source API"],
           "industries": ["Fintech"], "locations": ["Bengaluru"],
           "desired_roles": ["Backend Engineer"], "career_goals": "backend infrastructure for payments"}
GOOD = {"industry": "Fintech", "location": "Bengaluru, India", "tech_stack": ["Go", "PostgreSQL", "Docker"],
        "description": "Backend payments infrastructure for businesses"}
BAD = {"industry": "Gaming", "location": "Pune", "tech_stack": ["Unity", "C#"],
       "description": "Mobile games studio"}
UNKNOWN = {"industry": "unknown", "location": "unknown", "tech_stack": [], "description": "unknown"}


def test_weights_normalised_and_default():
    w = get_weights()
    assert abs(sum(w.values()) - 1.0) < 1e-9
    assert w["skills"] == pytest.approx(0.35)


def test_strong_match_scores_high():
    assert score_match(PROFILE, GOOD)["score"] >= 85


def test_poor_match_scores_low():
    assert score_match(PROFILE, BAD)["score"] <= 15


def test_score_bounds_even_with_empty_inputs():
    for p, s in [({}, {}), (PROFILE, UNKNOWN), ({}, GOOD)]:
        assert 0 <= score_match(p, s)["score"] <= 100


def test_unknown_is_neutral_and_flagged():
    r = score_match(PROFILE, UNKNOWN)
    assert len(r["unknown"]) == 5 and r["score"] == 50.0


def test_custom_weights():
    r = score_match(PROFILE, GOOD, {"skills": 1, "industry": 0, "experience": 0, "location": 0, "goals": 0})
    assert r["score"] == 100.0


def test_factors_have_evidence():
    assert all(f["evidence"] for f in score_match(PROFILE, GOOD)["factors"])
