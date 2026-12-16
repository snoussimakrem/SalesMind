import pytest
from app import app
from fastapi.testclient import TestClient

c = TestClient(app)


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("STORE", str(tmp_path / "test.sqlite"))
    monkeypatch.delenv("ENABLE_LLM", raising=False)


def post(**kwargs):
    sample = c.get("/config").json()["sample"]
    body = {k: v[0] if isinstance(v, list) else v for k, v in sample.items()}
    r = c.post("/run", json={**body, **kwargs})
    assert r.status_code == 200, r.text
    return r.json()


def test_api():
    assert c.get("/").status_code == 200
    assert c.post("/run", json={}).status_code == 422
    assert post()


def test_isolation():
    j = post()
    assert j["intent"] == "quote" and j["budget_mentioned"] == "600"
    assert not c.get("/crm/DEMO-31").json()
    c.post("/approve", json={"draft_id": j["draft_id"]})
    assert post()["prior_notes"] and not post(customer="DEMO-32")["prior_notes"]
    assert post(transcript="Do not cancel this plan")["intent"] == "clarify"
    assert post(transcript="I need a quote and a claim")["intent"] == "clarify"


def test_approval():
    j = post()
    body = {"draft_id": j["draft_id"]}
    assert c.post("/approve", json=body).status_code == 200
    assert c.post("/approve", json=body).status_code == 409
