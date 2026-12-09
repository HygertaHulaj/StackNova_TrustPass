"""Phase 4 acceptance journey against the INTEGRATED deployment (compose.yaml), through nginx only.

Usage (repository root, stack running):
    backend/.venv/Scripts/python infrastructure/scripts/acceptance_demo.py [--base http://localhost:8080] [--sku SKU]
    backend/.venv/Scripts/python infrastructure/scripts/acceptance_demo.py --recheck TP-XXXXXXXXXX   (after a restart)

Signs in as the synthetic demo owner (password from SEED_DEMO_PASSWORD in .env; never printed), creates a new
product draft, publishes v1 (a REAL TAR), checks the public page, verification, QR and an independent on-chain
read with `cast` inside the ethereum container, adds a lifecycle event, publishes v2, re-verifies v1 and v2 and
runs the tamper check. Exit code 0 only if every step passed. Creates real TARs on the demo chain.
"""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parents[2]
results: list[tuple[str, bool, str]] = []


def step(name: str, ok: bool, detail: str = "") -> bool:
    results.append((name, ok, detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}", flush=True)
    return ok


def env_value(key: str) -> str:
    if os.environ.get(key):
        return os.environ[key]
    for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith(f"{key}="):
            return line.split("=", 1)[1].split("#", 1)[0].strip()
    return ""


def cast_checksum(contract: str, index: int) -> str:
    """Independent of the TrustPass backend: ask Anvil directly through Foundry's cast."""
    argv = ["docker", "compose", "exec", "-T", "ethereum", "cast", "call", contract,
            "getChecksum(uint256)(bytes32)", str(index), "--rpc-url", "http://localhost:8545"]
    out = subprocess.run(  # noqa: S603 - fixed argv; docker is resolved from PATH by design
        argv,  # noqa: S607
        cwd=ROOT, capture_output=True, text=True, timeout=60, check=False,
    )
    return out.stdout.strip().removeprefix("0x").lower()


def wait_job(c: httpx.Client, job_id: str, limit: float = 90) -> dict[str, Any]:
    end = time.time() + limit
    while True:
        job: dict[str, Any] = c.get(f"/api/v1/publication-jobs/{job_id}").json()
        if job["status"] not in ("QUEUED", "PROCESSING") or time.time() > end:
            return job
        time.sleep(1)


def verify_versions(pub: httpx.Client, pid: str, versions: list[int]) -> None:
    for n in versions:
        v = pub.get(f"/api/v1/public/passports/{pid}/verify", params={"version": n}).json()
        step(f"verify v{n}", v["status"] == "VERIFIED" and v.get("registryCopy") == "MATCH",
             f"{v['status']} registryCopy={v.get('registryCopy')}")
        doc = pub.get(f"/api/v1/public/passports/{pid}", params={"version": n}).json()
        a = doc["anchor"]
        onchain = cast_checksum(a["contractAddress"], a["onchainIndex"])
        step(f"independent cast getChecksum v{n}", onchain == a["checksum"],
             f"index={a['onchainIndex']} contract={a['contractAddress']}")


def journey(base: str, sku: str) -> None:
    pub = httpx.Client(base_url=base, timeout=30)
    c = httpx.Client(base_url=base, timeout=30)
    ready = pub.get("/api/v1/health/ready")
    step("backend ready (registry + chain)", ready.status_code == 200, ready.text[:160])
    step("frontend served", pub.get("/").headers.get("content-type", "").startswith("text/html"))

    r = c.post("/api/v1/auth/login", json={"email": "owner@demo-furniture.example",
                                           "password": env_value("SEED_DEMO_PASSWORD")})
    if not step("sign in as synthetic owner", r.status_code == 200, f"HTTP {r.status_code}"):
        return

    seed = c.get("/api/v1/products", params={"q": "DEMO-CHAIR-001"}).json()["items"][0]
    src = c.get(f"/api/v1/products/{seed['id']}").json()
    fields = ["gtin", "modelName", "granularity", "batchNumber", "serialNumber", "originCountry", "manufacturedOn",
              "facilityName", "facilityCity", "facilityCountry", "weightGrams", "warrantyMonths",
              "sparePartsMonths", "attributes"]
    body: dict[str, Any] = {k: src[k] for k in fields if src.get(k) is not None}
    body.pop("gtin", None)
    body["sku"] = sku
    body["serialNumber"] = sku
    body["translations"] = {t["language"]: {k: v for k, v in t.items() if k != "language" and v is not None}
                            for t in src["translations"]}
    body["materials"] = [{k: v for k, v in m.items() if k != "position" and v is not None} for m in src["materials"]]
    r = c.post("/api/v1/products", json=body)
    if not step("create product draft", r.status_code == 201, f"HTTP {r.status_code} {r.text[:200]}"):
        return
    p = r.json()

    r = c.post(f"/api/v1/products/{p['id']}/publish", json={"expectedRevision": p["draftRevision"]})
    if not step("publish v1 queued", r.status_code == 202, f"HTTP {r.status_code} {r.text[:200]}"):
        return
    job = wait_job(c, r.json()["id"])
    if not step("worker: v1 SUCCEEDED (verified on-chain)", job["status"] == "SUCCEEDED",
                f"{job['status']} {job.get('errorCode') or ''}"):
        return
    state = c.get(f"/api/v1/products/{p['id']}/publication").json()
    pid, tar = state["passport"]["publicId"], state["passport"]["tarId"]
    step("real TAR created", tar.startswith("urn:tar:eip155.31337:0x"), f"{pid} {tar}")
    step("QR target uses PUBLIC_APP_URL", state["passport"]["publicUrl"].endswith(f"/p/{pid}"),
         state["passport"]["publicUrl"])

    page = pub.get(f"/p/{pid}")
    html = page.status_code == 200 and "text/html" in page.headers["content-type"]
    step("open /p/{publicId} directly (SPA fallback)", html)
    doc = pub.get(f"/api/v1/public/passports/{pid}")
    step("public passport without login", doc.status_code == 200 and doc.json()["passportVersion"] == 1)
    svg, png = pub.get(f"/api/v1/public/passports/{pid}/qr.svg"), pub.get(f"/api/v1/public/passports/{pid}/qr.png")
    step("QR SVG + PNG", svg.headers["content-type"].startswith("image/svg") and png.content[:4] == b"\x89PNG")
    verify_versions(pub, pid, [1])

    r = c.post(f"/api/v1/products/{p['id']}/lifecycle-events",
               json={"expectedRevision": p["draftRevision"], "type": "INSPECTED", "occurredAt": "2026-12-08T09:00:00Z",
                     "descriptionEn": "Quality inspection (deployment test).",
                     "descriptionSq": "Kontroll cilësie (test i vendosjes)."})
    step("add lifecycle event", r.status_code == 201, f"HTTP {r.status_code}")
    rev = c.get(f"/api/v1/products/{p['id']}").json()["draftRevision"]
    r = c.post(f"/api/v1/products/{p['id']}/publish", json={"expectedRevision": rev})
    job2 = wait_job(c, r.json()["id"]) if r.status_code == 202 else {"status": f"HTTP {r.status_code}"}
    step("publish v2 SUCCEEDED (PUT)", job2["status"] == "SUCCEEDED", f"{job2['status']} kind={job2.get('kind')}")

    v1 = pub.get(f"/api/v1/public/passports/{pid}", params={"version": 1}).json()
    step("previous version retrievable", v1["passportVersion"] == 1 and v1["isCurrent"] is False)
    verify_versions(pub, pid, [1, 2])

    cur = pub.get(f"/api/v1/public/passports/{pid}").json()["payload"]
    cur["product"]["weightGrams"] = cur["product"].get("weightGrams", 0) + 1
    bad = pub.post(f"/api/v1/public/passports/{pid}/verify-payload", json={"version": 2, "payload": cur}).json()
    step("tamper detected", bad["status"] == "MISMATCH", f"{bad['status']} changed={bad.get('changedFields')}")
    still = pub.get(f"/api/v1/public/passports/{pid}/verify").json()
    step("stored record still VERIFIED after tamper demo", still["status"] == "VERIFIED")
    print(json.dumps({"publicId": pid, "tarId": tar, "publicUrl": state["passport"]["publicUrl"]}))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8080")
    ap.add_argument("--sku", default=f"DEMO-STOOL-{int(time.time())}")
    ap.add_argument("--recheck", help="publicId: only re-verify all its versions (e.g. after a restart)")
    a = ap.parse_args()
    if a.recheck:
        pub = httpx.Client(base_url=a.base, timeout=30)
        doc = pub.get(f"/api/v1/public/passports/{a.recheck}")
        if step("passport retrievable", doc.status_code == 200, f"HTTP {doc.status_code}"):
            verify_versions(pub, a.recheck, list(range(1, doc.json()["currentVersion"] + 1)))
    else:
        journey(a.base, a.sku)
    failed = [n for n, ok, _ in results if not ok]
    print(f"\n{len(results) - len(failed)}/{len(results)} steps passed" + (f"; FAILED: {failed}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
