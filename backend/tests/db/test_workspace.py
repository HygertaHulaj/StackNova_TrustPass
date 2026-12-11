"""Sidebar workspace views: passports, evidence overview, audit log, organisation (fakes for Registry/chain)."""

from fastapi.testclient import TestClient

from tests.db.test_evidence_and_revocation import PDF, fresh, upload
from tests.db.test_publication import P, chair, publish, run_worker

API = "/api/v1"


def test_passports_list_only_published_and_scoped(
    owner: TestClient, owner2: TestClient, viewer: TestClient, sm, fakes
) -> None:  # type: ignore[no-untyped-def]
    assert owner.get(f"{API}/passports").json() == []
    p = chair(owner)
    upload(owner, p)
    p = fresh(owner, p)
    publish(owner, p)
    assert owner.get(f"{API}/passports").json() == []  # queued is not published
    run_worker(sm, fakes)
    items = viewer.get(f"{API}/passports").json()
    assert len(items) == 1
    it = items[0]
    assert it["status"] == "ACTIVE" and it["currentVersion"] == 1 and it["sku"] == "DEMO-CHAIR-001"
    assert it["publicUrl"].endswith(f"/p/{it['publicId']}") and it["evidenceCount"] == 1
    assert it["firstPublishedAt"] == it["lastPublishedAt"]
    assert owner.get(f"{API}/passports", params={"status": "REVOKED"}).json() == []
    assert owner2.get(f"{API}/passports").json() == []  # other organisation sees nothing

    owner.post(f"{P}/{p['id']}/revoke", json={"reason": "Synthetic revocation test"})
    run_worker(sm, fakes)
    revoked = owner.get(f"{API}/passports", params={"status": "REVOKED"}).json()
    assert [x["currentVersion"] for x in revoked] == [2]


def test_evidence_overview_sorted_by_expiry(owner: TestClient, owner2: TestClient) -> None:
    p = chair(owner)
    upload(owner, p, PDF, expiryDate="2027-06-01", title="Later")
    p = fresh(owner, p)
    upload(owner, p, PDF + b" ", expiryDate="2026-12-31", title="Sooner")
    p = fresh(owner, p)
    upload(owner, p, PDF + b"  ", expiryDate=None, title="No expiry", visibility="PRIVATE")
    rows = owner.get(f"{API}/evidence").json()
    assert [r["title"] for r in rows] == ["Sooner", "Later", "No expiry"]
    assert rows[0]["sku"] == "DEMO-CHAIR-001" and rows[0]["productName"] and "contentBase64" not in rows[0]
    assert owner2.get(f"{API}/evidence").json() == []


def test_audit_log_owner_only(owner: TestClient, editor: TestClient, owner2: TestClient) -> None:
    upload(owner, chair(owner))
    assert editor.get(f"{API}/audit-log").status_code == 403
    page = owner.get(f"{API}/audit-log", params={"pageSize": 5}).json()
    assert page["total"] >= 1 and page["items"][0]["action"] == "evidence.create"
    assert page["items"][0]["actorEmail"] == "owner@demo-furniture.example"
    assert all(e["action"] != "evidence.create" for e in owner2.get(f"{API}/audit-log").json()["items"])


def test_organization_profile(viewer: TestClient, owner2: TestClient) -> None:
    org = viewer.get(f"{API}/organization").json()
    assert org["publicIdentifier"] == "ORG-DEMO-01" and org["verificationStatus"] == "UNVERIFIED"
    roles = {m["email"].split("@")[0]: m["role"] for m in org["members"]}
    assert roles == {"owner": "OWNER", "editor": "EDITOR", "viewer": "VIEWER"}
    assert owner2.get(f"{API}/organization").json()["publicIdentifier"] == "ORG-DEMO-02"
