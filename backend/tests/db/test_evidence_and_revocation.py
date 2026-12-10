"""Evidence documents (P1-01) and revocation (T-A06 P1). Registry and chain are in-memory FAKES here."""

import base64
import hashlib
from typing import Any

from fastapi.testclient import TestClient

from app.modules.passports.builder import schema_errors
from tests.db.test_publication import PUB, P, chair, publish, run_worker

PDF = b"%PDF-1.7\n% synthetic test certificate\n%%EOF\n"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


def upload(c: TestClient, product: dict[str, Any], data: bytes = PDF, **extra: Any) -> Any:
    body = {
        "expectedRevision": product["draftRevision"],
        "documentType": "CERTIFICATE",
        "title": "FSC chain of custody (synthetic)",
        "issuer": "Demo Certification Body",
        "certificateNumber": "DEMO-COC-001",
        "issueDate": "2026-01-01",
        "expiryDate": "2027-01-01",
        "visibility": "PUBLIC",
        "fileName": "certificate.pdf",
        "contentBase64": base64.b64encode(data).decode(),
        **extra,
    }
    return c.post(f"{P}/{product['id']}/evidence", json=body)


def fresh(c: TestClient, product: dict[str, Any]) -> dict[str, Any]:
    return c.get(f"{P}/{product['id']}").json()  # type: ignore[no-any-return]


def test_upload_list_download_and_type_sniffing(owner: TestClient) -> None:
    p = chair(owner)
    r = upload(owner, p)
    assert r.status_code == 201, r.text
    doc = r.json()
    assert doc["sha256"] == hashlib.sha256(PDF).hexdigest() and doc["contentType"] == "application/pdf"
    assert doc["reviewStatus"] == "SELF_DECLARED" and doc["firstPublishedVersion"] is None
    assert fresh(owner, p)["draftRevision"] == p["draftRevision"] + 1  # an attachment is a draft change
    assert [d["id"] for d in owner.get(f"{P}/{p['id']}/evidence").json()] == [doc["id"]]
    f = owner.get(f"{P}/{p['id']}/evidence/{doc['id']}/file")
    assert f.status_code == 200 and f.content == PDF and f.headers["x-content-type-options"] == "nosniff"
    assert f.headers["content-disposition"].startswith("attachment")

    p = fresh(owner, p)
    # the declared name says .pdf but the bytes are PNG: the content decides
    assert upload(owner, p, PNG, fileName="x.pdf").json()["contentType"] == "image/png"
    p = fresh(owner, p)
    assert upload(owner, p).json()["code"] == "evidence_duplicate"
    bad = upload(owner, p, b"MZ\x90\x00 not a document")
    assert bad.status_code == 422 and bad.json()["code"] == "evidence_unsupported_type"
    big = upload(owner, p, b"%PDF-" + b"0" * (4 * 1024 * 1024))
    assert big.status_code == 413 and big.json()["code"] == "evidence_too_large"
    assert upload(owner, p, expiryDate="2025-01-01").status_code == 422  # expiry before issue
    assert upload(owner, p, title="   ").status_code == 422


def test_evidence_permissions_and_tenancy(owner: TestClient, viewer: TestClient, owner2: TestClient) -> None:
    p = chair(owner)
    assert upload(viewer, p).status_code == 403
    doc = upload(owner, p).json()
    assert owner2.get(f"{P}/{p['id']}/evidence").status_code == 404
    assert owner2.get(f"{P}/{p['id']}/evidence/{doc['id']}/file").status_code == 404
    assert viewer.get(f"{P}/{p['id']}/evidence").status_code == 200  # read-only roles may read


def test_public_evidence_is_anchored_and_downloadable(owner: TestClient, anon: TestClient, sm, fakes) -> None:  # type: ignore[no-untyped-def]
    p = chair(owner)
    public = upload(owner, p).json()
    p = fresh(owner, p)
    private = upload(owner, p, PNG, visibility="PRIVATE", title="Internal supplier invoice").json()
    p = fresh(owner, p)
    publish(owner, p)
    assert run_worker(sm, fakes).status == "SUCCEEDED"
    pid = owner.get(f"{P}/{p['id']}/publication").json()["passport"]["publicId"]

    payload = anon.get(f"{PUB}/{pid}").json()["payload"]
    assert schema_errors(payload) == []
    assert payload["complianceEvidence"] == [
        {
            "documentType": "CERTIFICATE",
            "title": "FSC chain of custody (synthetic)",
            "issuer": "Demo Certification Body",
            "certificateNumber": "DEMO-COC-001",
            "issueDate": "2026-01-01",
            "expiryDate": "2027-01-01",
            "sha256": public["sha256"],
            "reviewStatus": "SELF_DECLARED",
        }
    ]  # the PRIVATE document never reaches the public payload
    assert anon.get(f"{PUB}/{pid}/verify").json()["status"] == "VERIFIED"

    f = anon.get(f"{PUB}/{pid}/evidence/{public['sha256']}")
    assert f.status_code == 200 and hashlib.sha256(f.content).hexdigest() == public["sha256"]
    assert anon.get(f"{PUB}/{pid}/evidence/{private['sha256']}").status_code == 404
    assert anon.get(f"{PUB}/{pid}/evidence/{'0' * 64}").status_code == 404
    assert anon.get(f"{PUB}/{pid}/evidence/NOT-A-HASH").status_code == 422

    docs = {d["id"]: d for d in owner.get(f"{P}/{p['id']}/evidence").json()}
    assert docs[public["id"]]["firstPublishedVersion"] == 1 and docs[private["id"]]["firstPublishedVersion"] is None
    p = fresh(owner, p)
    gone = owner.delete(f"{P}/{p['id']}/evidence/{public['id']}", params={"expectedRevision": p["draftRevision"]})
    assert gone.status_code == 409 and gone.json()["code"] == "evidence_published"
    ok = owner.delete(f"{P}/{p['id']}/evidence/{private['id']}", params={"expectedRevision": p["draftRevision"]})
    assert ok.status_code == 204


def test_unpublished_evidence_is_not_public(owner: TestClient, anon: TestClient, sm, fakes) -> None:  # type: ignore[no-untyped-def]
    p = chair(owner)
    publish(owner, p)
    run_worker(sm, fakes)
    pid = owner.get(f"{P}/{p['id']}/publication").json()["passport"]["publicId"]
    doc = upload(owner, fresh(owner, p)).json()  # attached after v1: not listed in any published version yet
    assert anon.get(f"{PUB}/{pid}/evidence/{doc['sha256']}").status_code == 404


def test_revocation_is_a_new_anchored_version(
    owner: TestClient, editor: TestClient, anon: TestClient, sm, fakes
) -> None:  # type: ignore[no-untyped-def]
    p = chair(owner)
    reason = {"reason": "Batch recalled for a faulty bracket (synthetic)"}
    assert owner.post(f"{P}/{p['id']}/revoke", json=reason).json()["code"] == "not_published"
    publish(owner, p)
    run_worker(sm, fakes)
    # unpublished draft edits must NOT be published by a revocation
    p = fresh(owner, p)
    owner.patch(f"{P}/{p['id']}", json={"expectedRevision": p["draftRevision"], "modelName": "Changed after v1"})

    assert editor.post(f"{P}/{p['id']}/revoke", json=reason).status_code == 403
    assert owner.post(f"{P}/{p['id']}/revoke", json={"reason": ""}).status_code == 422
    job = owner.post(f"{P}/{p['id']}/revoke", json=reason)
    assert job.status_code == 202, job.text
    assert job.json()["passportVersion"] == 2 and job.json()["kind"] == "UPDATE"
    assert owner.post(f"{P}/{p['id']}/revoke", json=reason).json()["code"] == "publication_in_progress"
    assert run_worker(sm, fakes).status == "SUCCEEDED"

    state = owner.get(f"{P}/{p['id']}/publication").json()
    pid = state["passport"]["publicId"]
    assert state["passport"]["status"] == "REVOKED" and state["passport"]["currentVersion"] == 2
    pub = anon.get(f"{PUB}/{pid}").json()
    first = anon.get(f"{PUB}/{pid}", params={"version": 1}).json()
    v1 = first["payload"]
    assert pub["status"] == "REVOKED" and pub["payload"]["status"] == "REVOKED"
    assert pub["payload"]["product"] == v1["product"]  # same claims as v1, only the status changed
    assert pub["payload"]["previousChecksum"] == first["anchor"]["checksum"]
    assert schema_errors(pub["payload"]) == []
    # revocation changes the business status, not past integrity
    assert anon.get(f"{PUB}/{pid}/verify", params={"version": 1}).json()["status"] == "VERIFIED"
    assert anon.get(f"{PUB}/{pid}/verify", params={"version": 2}).json()["status"] == "VERIFIED"

    p = fresh(owner, p)
    again = owner.post(f"{P}/{p['id']}/publish", json={"expectedRevision": p["draftRevision"]})
    assert again.status_code == 409 and again.json()["code"] == "passport_revoked"
    assert owner.post(f"{P}/{p['id']}/revoke", json=reason).json()["code"] == "passport_revoked"
