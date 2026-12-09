"""Publication, public read, verification and tamper demo. Registry and chain are in-memory FAKES here
(tests/unit/fakes.py, modelling observed dcap-web behaviour); the real-stack test is test_publication_real.py."""

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session, sessionmaker

from app.database.models import PassportVersion, PublicationJob
from app.main import app
from app.modules.passports.builder import schema_errors
from app.modules.passports.clients import get_chain, get_registry
from app.modules.passports.publication import mark_interrupted, process_next
from tests.unit.fakes import FakeChain, FakeRegistry

P = "/api/v1/products"
PUB = "/api/v1/public/passports"


@pytest.fixture()
def fakes(sm: sessionmaker[Session]) -> Iterator[tuple[FakeRegistry, FakeChain]]:
    chain = FakeChain()
    registry = FakeRegistry(chain)
    app.dependency_overrides[get_chain] = lambda: chain
    app.dependency_overrides[get_registry] = lambda: registry
    yield registry, chain
    app.dependency_overrides.pop(get_chain, None)
    app.dependency_overrides.pop(get_registry, None)


def chair(c: TestClient) -> dict[str, Any]:
    item = c.get(P, params={"q": "DEMO-CHAIR-001"}).json()["items"][0]
    return c.get(f"{P}/{item['id']}").json()  # type: ignore[no-any-return]


def run_worker(sm: sessionmaker[Session], fakes: tuple[FakeRegistry, FakeChain]) -> PublicationJob:
    job = process_next(sm, fakes[0], fakes[1], 31337)
    assert job is not None
    return job


def publish(c: TestClient, product: dict[str, Any], rev: int | None = None) -> dict[str, Any]:
    r = c.post(f"{P}/{product['id']}/publish", json={"expectedRevision": rev or product["draftRevision"]})
    assert r.status_code == 202, r.text
    return r.json()  # type: ignore[no-any-return]


def test_first_publish_end_to_end(owner: TestClient, anon: TestClient, sm, fakes) -> None:  # type: ignore[no-untyped-def]
    p = chair(owner)
    job = publish(owner, p)
    assert job["status"] == "QUEUED" and job["kind"] == "CREATE" and job["passportVersion"] == 1
    assert owner.get(f"/api/v1/publication-jobs/{job['id']}").json()["status"] == "QUEUED"
    assert run_worker(sm, fakes).status == "SUCCEEDED"

    state = owner.get(f"{P}/{p['id']}/publication").json()
    pid = state["passport"]["publicId"]
    assert state["passport"]["currentVersion"] == 1 and state["passport"]["tarId"].startswith("urn:tar:eip155.31337:")
    assert state["hasUnpublishedChanges"] is False and state["versions"][0]["onchainIndex"] == 0
    assert state["passport"]["publicUrl"].endswith(f"/p/{pid}")

    pub = anon.get(f"{PUB}/{pid}").json()  # no login
    assert pub["payload"]["passportId"] == pid and pub["payload"]["publicationId"] == job["id"]
    assert schema_errors(pub["payload"]) == []
    assert "previousChecksum" not in pub["payload"]
    assert pub["anchor"]["checksum"] == job["checksum"]
    v = anon.get(f"{PUB}/{pid}/verify").json()
    assert v["status"] == "VERIFIED" and v["registryCopy"] == "MATCH"
    assert v["calculatedChecksum"] == v["blockchainChecksum"] == job["checksum"]
    assert v["hashAlgorithm"] == "SHA-256" and v["canonicalization"]
    assert anon.get(f"{PUB}/{pid}/qr.svg").headers["content-type"].startswith("image/svg+xml")
    png = anon.get(f"{PUB}/{pid}/qr.png")
    assert png.status_code == 200 and png.content[:4] == b"\x89PNG"
    assert owner.get(P, params={"q": "DEMO-CHAIR"}).json()["items"][0]["publishedVersion"] == 1


def test_only_publishers_can_publish(editor: TestClient, viewer: TestClient, fakes) -> None:  # type: ignore[no-untyped-def]
    p = chair(editor)
    for c in (editor, viewer):
        r = c.post(f"{P}/{p['id']}/publish", json={"expectedRevision": 1})
        assert r.status_code == 403 and r.json()["code"] == "forbidden_role"


def test_not_ready_product_rejected(owner: TestClient, fakes) -> None:  # type: ignore[no-untyped-def]
    p = owner.post(P, json={"sku": "HALF-1"}).json()
    r = owner.post(f"{P}/{p['id']}/publish", json={"expectedRevision": 1})
    assert r.status_code == 422 and r.json()["code"] == "not_ready"
    assert any(i["code"] == "COMPOSITION_EMPTY" for i in r.json()["issues"])


def test_one_active_job_and_no_empty_versions(owner: TestClient, sm, fakes) -> None:  # type: ignore[no-untyped-def]
    p = chair(owner)
    publish(owner, p)
    again = owner.post(f"{P}/{p['id']}/publish", json={"expectedRevision": 1})
    assert again.status_code == 409 and again.json()["code"] == "publication_in_progress"
    run_worker(sm, fakes)
    same = owner.post(f"{P}/{p['id']}/publish", json={"expectedRevision": 1})
    assert same.status_code == 409 and same.json()["code"] == "no_changes"
    stale = owner.post(f"{P}/{p['id']}/publish", json={"expectedRevision": 7})
    assert stale.status_code == 409 and stale.json()["code"] == "revision_conflict"


def test_update_with_lifecycle_event_creates_v2_and_keeps_v1(owner: TestClient, anon: TestClient, sm, fakes) -> None:  # type: ignore[no-untyped-def]
    registry, _ = fakes
    p = chair(owner)
    publish(owner, p)
    run_worker(sm, fakes)
    ev = owner.post(
        f"{P}/{p['id']}/lifecycle-events",
        json={
            "expectedRevision": 1,
            "type": "REPAIRED",
            "occurredAt": "2026-12-01T10:00:00Z",
            "descriptionSq": "U zëvendësua një këmbë.",
            "descriptionEn": "One leg replaced.",
        },
    )
    assert ev.status_code == 201 and ev.json()["actor"] == "Demo Furniture Workshop (synthetic)"
    job2 = publish(owner, p, rev=2)
    assert job2["kind"] == "UPDATE" and job2["passportVersion"] == 2
    assert run_worker(sm, fakes).status == "SUCCEEDED"
    assert registry.calls == 2

    pid = owner.get(f"{P}/{p['id']}/publication").json()["passport"]["publicId"]
    v1, v2 = anon.get(f"{PUB}/{pid}", params={"version": 1}).json(), anon.get(f"{PUB}/{pid}").json()
    assert v2["passportVersion"] == 2 and v2["isCurrent"] and not v1["isCurrent"]
    assert v2["payload"]["previousChecksum"] == v1["anchor"]["checksum"]
    assert v2["anchor"]["onchainIndex"] == 1 and v2["anchor"]["tarId"] == v1["anchor"]["tarId"]
    assert [e["type"] for e in v2["payload"]["lifecycleEvents"]] == ["REPAIRED"]
    assert v1["payload"]["lifecycleEvents"] == []
    assert [x["passportVersion"] for x in v2["versions"]] == [2, 1]
    for n in (1, 2):
        assert anon.get(f"{PUB}/{pid}/verify", params={"version": n}).json()["status"] == "VERIFIED"
    events = owner.get(f"{P}/{p['id']}/lifecycle-events").json()
    assert events[0]["firstPublishedVersion"] == 2
    r = owner.delete(f"{P}/{p['id']}/lifecycle-events/{events[0]['id']}", params={"expectedRevision": 2})
    assert r.status_code == 409 and r.json()["code"] == "event_published"


def test_drafts_never_leak_to_public(owner: TestClient, anon: TestClient, sm, fakes) -> None:  # type: ignore[no-untyped-def]
    p = chair(owner)
    publish(owner, p)
    run_worker(sm, fakes)
    pid = owner.get(f"{P}/{p['id']}/publication").json()["passport"]["publicId"]
    owner.put(f"{P}/{p['id']}/translations/en", json={"expectedRevision": 1, "productName": "SECRET DRAFT NAME"})
    assert "SECRET DRAFT NAME" not in anon.get(f"{PUB}/{pid}").text
    assert owner.get(f"{P}/{p['id']}/publication").json()["hasUnpublishedChanges"] is True


def test_unpublished_and_unknown_passports_are_404(owner: TestClient, anon: TestClient, sm, fakes) -> None:  # type: ignore[no-untyped-def]
    registry, chain = fakes
    chain.up = False
    p = chair(owner)
    publish(owner, p)
    run_worker(sm, fakes)  # fails -> passport row exists but has no version
    pid = owner.get(f"{P}/{p['id']}/publication").json()["passport"]["publicId"]
    for path in (f"{PUB}/{pid}", f"{PUB}/{pid}/verify", f"{PUB}/{pid}/qr.svg", f"{PUB}/TP-0000000000"):
        assert anon.get(path).status_code == 404, path


def test_chain_down_before_write_fails_safely(owner: TestClient, sm, fakes) -> None:  # type: ignore[no-untyped-def]
    registry, chain = fakes
    chain.up = False
    p = chair(owner)
    publish(owner, p)
    job = run_worker(sm, fakes)
    assert (job.status, job.error_code, registry.calls) == ("FAILED", "CHAIN_UNAVAILABLE", 0)
    chain.up = True
    publish(owner, p)  # FAILED is safe to retry by hand
    assert run_worker(sm, fakes).status == "SUCCEEDED"


def test_silent_push_failure_is_detected(owner: TestClient, anon: TestClient, sm, fakes) -> None:  # type: ignore[no-untyped-def]
    registry, _ = fakes
    p = chair(owner)
    publish(owner, p)
    run_worker(sm, fakes)
    owner.patch(f"{P}/{p['id']}", json={"expectedRevision": 1, "warrantyMonths": 36})
    registry.drop_push = True  # KI-02: Registry answers 201 but nothing reaches the chain
    publish(owner, p, rev=2)
    job = run_worker(sm, fakes)
    assert (job.status, job.error_code) == ("FAILED", "REGISTRY_ONCHAIN_DIVERGENCE")
    pid = owner.get(f"{P}/{p['id']}/publication").json()["passport"]["publicId"]
    assert anon.get(f"{PUB}/{pid}").json()["currentVersion"] == 1  # previous version stays current
    registry.drop_push = False
    publish(owner, p, rev=2)
    assert run_worker(sm, fakes).status == "SUCCEEDED"
    v2 = anon.get(f"{PUB}/{pid}").json()["anchor"]
    assert (v2["registryVersion"], v2["onchainIndex"]) == (3, 1)  # KI-07: they diverge; we store both
    assert anon.get(f"{PUB}/{pid}/verify").json()["status"] == "VERIFIED"


def test_ambiguous_write_then_reconcile_found(owner: TestClient, sm, fakes) -> None:  # type: ignore[no-untyped-def]
    registry, _ = fakes
    registry.lose_response = True
    p = chair(owner)
    job = publish(owner, p)
    done = run_worker(sm, fakes)
    assert (done.status, done.error_code) == ("UNKNOWN", "AMBIGUOUS_WRITE")
    blocked = owner.post(f"{P}/{p['id']}/publish", json={"expectedRevision": 1})
    assert blocked.json()["code"] == "publication_in_progress"  # never auto-retried, never doubled
    assert process_next(sm, registry, fakes[1], 31337) is None
    registry.lose_response = False
    r = owner.post(f"/api/v1/publication-jobs/{job['id']}/reconcile")
    assert r.status_code == 200 and r.json()["status"] == "SUCCEEDED"
    state = owner.get(f"{P}/{p['id']}/publication").json()
    assert state["passport"]["currentVersion"] == 1 and registry.calls == 1


def test_ambiguous_write_then_reconcile_not_found(owner: TestClient, editor: TestClient, sm, fakes) -> None:  # type: ignore[no-untyped-def]
    registry, _ = fakes
    registry.fail_before_write = True
    p = chair(owner)
    job = publish(owner, p)
    assert run_worker(sm, fakes).status == "UNKNOWN"
    assert editor.post(f"/api/v1/publication-jobs/{job['id']}/reconcile").status_code == 403
    r = owner.post(f"/api/v1/publication-jobs/{job['id']}/reconcile")
    assert (r.json()["status"], r.json()["errorCode"]) == ("FAILED", "NOT_IN_REGISTRY")
    assert owner.post(f"/api/v1/publication-jobs/{job['id']}/reconcile").json()["code"] == "not_unknown"


def test_tamper_demo(owner: TestClient, anon: TestClient, sm, fakes) -> None:  # type: ignore[no-untyped-def]
    p = chair(owner)
    publish(owner, p)
    run_worker(sm, fakes)
    pid = owner.get(f"{P}/{p['id']}/publication").json()["passport"]["publicId"]
    doc = anon.get(f"{PUB}/{pid}").json()["payload"]
    same = anon.post(f"{PUB}/{pid}/verify-payload", json={"version": 1, "payload": doc}).json()
    assert same["status"] == "VERIFIED" and same["changedFields"] == []
    doc["composition"][0]["percentageBasisPoints"] = 9000
    doc["product"]["originCountry"] = "DE"
    bad = anon.post(f"{PUB}/{pid}/verify-payload", json={"version": 1, "payload": doc}).json()
    assert bad["status"] == "MISMATCH" and bad["calculatedChecksum"] != bad["blockchainChecksum"]
    assert bad["changedFields"] == ["composition[0].percentageBasisPoints", "product.originCountry"]
    assert anon.get(f"{PUB}/{pid}/verify").json()["status"] == "VERIFIED"  # the record itself is untouched


def test_verify_reports_unavailable_chain(owner: TestClient, anon: TestClient, sm, fakes) -> None:  # type: ignore[no-untyped-def]
    p = chair(owner)
    publish(owner, p)
    run_worker(sm, fakes)
    pid = owner.get(f"{P}/{p['id']}/publication").json()["passport"]["publicId"]
    fakes[1].up = False
    assert anon.get(f"{PUB}/{pid}/verify").json()["status"] == "UNAVAILABLE"  # never a false VERIFIED


def test_other_org_cannot_see_publication(owner: TestClient, owner2: TestClient, sm, fakes) -> None:  # type: ignore[no-untyped-def]
    p = chair(owner)
    job = publish(owner, p)
    assert owner2.get(f"{P}/{p['id']}/publication").status_code == 404
    assert owner2.post(f"{P}/{p['id']}/publish", json={"expectedRevision": 1}).status_code == 404
    assert owner2.get(f"/api/v1/publication-jobs/{job['id']}").status_code == 404
    assert owner2.get(f"{P}/{p['id']}/lifecycle-events").status_code == 404


def test_published_versions_are_immutable(owner: TestClient, sm, fakes) -> None:  # type: ignore[no-untyped-def]
    publish(owner, chair(owner))
    run_worker(sm, fakes)
    with sm() as db:
        for stmt in ("UPDATE passport_versions SET checksum = repeat('0', 64)", "DELETE FROM passport_versions"):
            with pytest.raises(DBAPIError, match="insert-only"):
                db.execute(text(stmt))
            db.rollback()
        assert db.scalar(select(PassportVersion.checksum)) != "0" * 64


def test_interrupted_job_becomes_unknown(owner: TestClient, sm, fakes) -> None:  # type: ignore[no-untyped-def]
    job = publish(owner, chair(owner))
    with sm() as db:
        db.execute(text("UPDATE publication_jobs SET status='PROCESSING'"))
        db.commit()
        assert mark_interrupted(db) == 1
    got = owner.get(f"/api/v1/publication-jobs/{job['id']}").json()
    assert (got["status"], got["errorCode"]) == ("UNKNOWN", "WORKER_INTERRUPTED")


def test_lifecycle_event_validation(owner: TestClient, fakes) -> None:  # type: ignore[no-untyped-def]
    p = chair(owner)
    base = {"expectedRevision": 1, "type": "INSPECTED"}
    assert (
        owner.post(f"{P}/{p['id']}/lifecycle-events", json={**base, "occurredAt": "2999-01-01T00:00:00Z"}).status_code
        == 422
    )
    assert (
        owner.post(f"{P}/{p['id']}/lifecycle-events", json={**base, "occurredAt": "2026-12-01T10:00:00"}).status_code
        == 422
    )
    assert (
        owner.post(
            f"{P}/{p['id']}/lifecycle-events", json={**base, "type": "SOLD", "occurredAt": "2026-12-01T10:00:00Z"}
        ).status_code
        == 422
    )
    ok = owner.post(f"{P}/{p['id']}/lifecycle-events", json={**base, "occurredAt": "2026-12-01T10:00:00Z"})
    assert ok.status_code == 201
    assert (
        owner.delete(f"{P}/{p['id']}/lifecycle-events/{ok.json()['id']}", params={"expectedRevision": 2}).status_code
        == 204
    )
