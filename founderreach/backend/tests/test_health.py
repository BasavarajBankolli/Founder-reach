def test_health_reports_modes(client):
    r = client.get("/health").json()
    assert r["status"] == "ok" and r["smtp_configured"] is False and "llm_provider" in r
