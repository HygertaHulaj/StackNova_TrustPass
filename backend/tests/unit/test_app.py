from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_live_and_request_id() -> None:
    r = client.get("/api/v1/health/live", headers={"X-Request-ID": "abcdef123456"})
    assert r.status_code == 200 and r.json() == {"status": "ok"}
    assert r.headers["X-Request-ID"] == "abcdef123456"


def test_unknown_route_is_problem_json() -> None:
    r = client.get("/api/v1/nope")
    assert r.status_code == 404
    assert r.headers["content-type"].startswith("application/problem+json")
    body = r.json()
    assert body["status"] == 404 and body["instance"] == "/api/v1/nope" and body["requestId"]
