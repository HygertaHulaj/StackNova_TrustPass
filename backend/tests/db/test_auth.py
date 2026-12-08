from fastapi.testclient import TestClient

from .conftest import PASSWORD


def test_login_sets_httponly_strict_cookie_and_me(anon: TestClient) -> None:
    r = anon.post("/api/v1/auth/login", json={"email": "Owner@Demo-Furniture.example", "password": PASSWORD})
    assert r.status_code == 200
    cookie = r.headers["set-cookie"].lower()
    assert "tp_session=" in cookie and "httponly" in cookie and "samesite=strict" in cookie and "path=/api" in cookie
    assert r.json()["memberships"][0] == {
        **r.json()["memberships"][0],
        "role": "OWNER",
        "organizationIdentifier": "ORG-DEMO-01",
    }
    me = anon.get("/api/v1/auth/me")
    assert me.status_code == 200 and me.json()["email"] == "owner@demo-furniture.example"
    assert "passwordHash" not in me.json()


def test_wrong_password_and_unknown_user_look_identical(anon: TestClient) -> None:
    a = anon.post("/api/v1/auth/login", json={"email": "owner@demo-furniture.example", "password": "wrong-password"})
    b = anon.post("/api/v1/auth/login", json={"email": "nobody@demo-furniture.example", "password": "wrong-password"})
    assert a.status_code == b.status_code == 401
    assert a.json()["code"] == b.json()["code"] == "invalid_credentials"


def test_me_requires_session(anon: TestClient) -> None:
    r = anon.get("/api/v1/auth/me")
    assert r.status_code == 401 and r.headers["content-type"].startswith("application/problem+json")


def test_tampered_cookie_rejected(anon: TestClient) -> None:
    anon.cookies.set("tp_session", "eyJhbGciOiJIUzI1NiJ9.e30.invalid", path="/api")
    assert anon.get("/api/v1/auth/me").status_code == 401


def test_logout_clears_session(owner: TestClient) -> None:
    assert owner.post("/api/v1/auth/logout").status_code == 204
    assert owner.get("/api/v1/auth/me").status_code == 401


def test_login_throttled_after_five_failures(anon: TestClient) -> None:
    body = {"email": "editor@demo-furniture.example", "password": "wrong-password"}
    for _ in range(5):
        assert anon.post("/api/v1/auth/login", json=body).status_code == 401
    r = anon.post("/api/v1/auth/login", json={**body, "password": PASSWORD})
    assert r.status_code == 429 and r.json()["code"] == "login_throttled"


def test_foreign_origin_rejected(anon: TestClient) -> None:
    r = anon.post(
        "/api/v1/auth/login",
        headers={"Origin": "https://evil.example"},
        json={"email": "owner@demo-furniture.example", "password": PASSWORD},
    )
    assert r.status_code == 403 and r.json()["code"] == "origin_not_allowed"


def test_non_json_body_rejected(anon: TestClient) -> None:
    r = anon.post(
        "/api/v1/auth/login",
        content=b"email=x&password=y",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert r.status_code == 415


def test_login_writes_audit_without_secrets(sm, anon: TestClient) -> None:  # type: ignore[no-untyped-def]
    from sqlalchemy import select

    from app.database.models import AuditLog

    anon.post("/api/v1/auth/login", json={"email": "owner@demo-furniture.example", "password": PASSWORD})
    with sm() as db:
        rows = db.scalars(select(AuditLog).where(AuditLog.action == "auth.login")).all()
    assert len(rows) == 1 and PASSWORD not in str(rows[0].details)
