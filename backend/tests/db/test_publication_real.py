"""REAL end-to-end publication: real dcap-web Registry + Anvil chain (compose.dev), real test DB.
Run with: pytest -m compellio. Creates a new TAR on the dev chain each run (per-environment data)."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.integrations.compellio.blockchain import ChainReader
from app.integrations.compellio.registry import RegistryClient
from app.modules.passports.publication import process_next

from .test_publication import PUB, P, chair, publish

pytestmark = pytest.mark.compellio


def test_real_publish_update_verify_tamper(owner: TestClient, anon: TestClient, sm: sessionmaker[Session]) -> None:
    s = get_settings()
    registry = RegistryClient(s.registry_url, timeout=s.registry_timeout_seconds)
    chain = ChainReader(s.blockchain_rpc_url)
    try:
        p = chair(owner)
        publish(owner, p)
        job = process_next(sm, registry, chain, s.blockchain_chain_id)
        assert job is not None and job.status == "SUCCEEDED", (job and job.error_code, job and job.error_detail)
        pid = owner.get(f"{P}/{p['id']}/publication").json()["passport"]["publicId"]

        v = anon.get(f"{PUB}/{pid}/verify").json()
        assert v["status"] == "VERIFIED" and v["registryCopy"] == "MATCH", v

        owner.post(
            f"{P}/{p['id']}/lifecycle-events",
            json={
                "expectedRevision": 1,
                "type": "INSPECTED",
                "occurredAt": "2026-12-05T08:00:00Z",
                "descriptionSq": "Kontroll cilësie.",
                "descriptionEn": "Quality check.",
            },
        )
        publish(owner, p, rev=2)
        job2 = process_next(sm, registry, chain, s.blockchain_chain_id)
        assert job2 is not None and job2.status == "SUCCEEDED", job2 and job2.error_code

        for n in (1, 2):
            r = anon.get(f"{PUB}/{pid}/verify", params={"version": n}).json()
            assert r["status"] == "VERIFIED" and r["registryCopy"] == "MATCH", r
        doc = anon.get(f"{PUB}/{pid}").json()["payload"]
        doc["product"]["weightGrams"] += 1
        bad = anon.post(f"{PUB}/{pid}/verify-payload", json={"version": 2, "payload": doc}).json()
        assert bad["status"] == "MISMATCH" and bad["changedFields"] == ["product.weightGrams"]
    finally:
        registry.close()
