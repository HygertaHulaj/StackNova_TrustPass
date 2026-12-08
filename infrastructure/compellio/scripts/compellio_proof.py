"""Phase 1 Compellio proof-of-integration experiments (CP-03 .. CP-12, CP-14, CP-17).

Runs against a REAL Compellio Registry + chain. No mocks. Writes sanitized evidence to
contracts/examples/compellio/ and a machine-readable result file.

Usage (from repo root, with the upstream stack running):
    backend/.venv/Scripts/python infrastructure/compellio/scripts/compellio_proof.py
Env: REGISTRY_URL (default http://localhost:6060), BLOCKCHAIN_RPC_URL (default http://localhost:8545)
"""

from __future__ import annotations

import concurrent.futures
import hashlib
import json
import os
import sys
import time
import uuid
from pathlib import Path

import httpx
import rfc8785
from web3 import Web3

ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = ROOT / "contracts" / "examples" / "compellio"
ABI = json.loads((ROOT / "backend/app/integrations/compellio/contracts/DCAPv2.abi.json").read_text())
REGISTRY = os.environ.get("REGISTRY_URL", "http://localhost:6060").rstrip("/")
RPC = os.environ.get("BLOCKCHAIN_RPC_URL", "http://localhost:8545")
TAR_API = f"{REGISTRY}/api/v1/TAR"

results: list[dict] = []


def record(test_id: str, name: str, expected: str, actual: str, passed: bool | None, **extra) -> None:
    status = "PASS" if passed else ("FAIL" if passed is False else "INFO")
    results.append({"test": test_id, "name": name, "expected": expected, "actual": actual, "status": status, **extra})
    print(f"[{status}] {test_id} {name}\n    expected: {expected}\n    actual:   {actual}")


def jcs(obj) -> bytes:
    return rfc8785.dumps(obj)


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def save(name: str, data) -> None:
    EXAMPLES.mkdir(parents=True, exist_ok=True)
    (EXAMPLES / name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def contract_for(tar_id: str):
    addr = tar_id.split(":")[-1]
    addr = addr if addr.lower().startswith("0x") else "0x" + addr
    return w3.eth.contract(address=Web3.to_checksum_address(addr), abi=ABI)


def onchain(tar_id: str, index: int) -> str:
    return contract_for(tar_id).functions.getChecksum(index).call().hex().removeprefix("0x").lower()


nonce = uuid.uuid4().hex[:8]
passport_v1 = {
    "schemaVersion": "0.1.0-proof",
    "type": "DigitalProductPassport",
    "passportId": f"TP-PROOF-{nonce}",
    "granularity": "ITEM",
    "product": {
        "name": {"en": "Oak Dining Table (synthetic test data)", "sq": "Tavolinë ngrënieje nga lisi (të dhëna testuese)"},
        "sku": "PROOF-OAK-01",
        "serialNumber": f"PROOF-{nonce}",
        "originCountry": "XK",
        "weightGrams": 42000,
        "warrantyMonths": 60,
    },
    "composition": [
        {"material": "Oak wood", "percentageBasisPoints": 8500},
        {"material": "Steel", "percentageBasisPoints": 1000},
        {"material": "Other", "percentageBasisPoints": 500},
    ],
    "circularity": {"repairInstructions": {"en": "Replace damaged fasteners.", "sq": "Zëvendësoni lidhëset e dëmtuara; çdo pjesë."}},
    "lifecycleEvents": [],
    "status": "ACTIVE",
}

client = httpx.Client(timeout=httpx.Timeout(180.0, connect=5.0))
w3 = Web3(Web3.HTTPProvider(RPC))

# ---- CP-02 chain
chain_id = w3.eth.chain_id
record("CP-02", "RPC chain id", "31337", str(chain_id), chain_id == 31337)

# ---- CP-03 register with JCS bytes
body_v1 = jcs(passport_v1)
expected_v1 = sha(body_v1)
t0 = time.monotonic()
r = client.post(TAR_API, content=body_v1, headers={"Content-Type": "application/json; charset=utf-8"})
post_secs = round(time.monotonic() - t0, 2)
tar = r.json() if r.headers.get("content-type", "").startswith("application/json") else {"raw": r.text}
save("01-post-tar-response.json", {"request_body_jcs": body_v1.decode("utf-8"), "status": r.status_code, "seconds": post_secs, "response": tar})
record("CP-03", "POST /TAR returns 201 + fields", "201; keys id,receipt,data,checksum,version,_sdHashes",
       f"{r.status_code}; keys {sorted(tar.keys())}; {post_secs}s", r.status_code == 201 and {"id", "version", "checksum", "data"} <= tar.keys(),
       seconds=post_secs)
tar_id = tar["id"]
record("CP-P1-4", "TAR id format", "urn:tar:eip155.31337:<address>", tar_id, tar_id.startswith("urn:tar:eip155.31337:"))
record("CP-09a", "Registry checksum == sha256(JCS(payload))", expected_v1, tar["checksum"],
       tar["checksum"].lower().removeprefix("0x") == expected_v1)
record("CP-P1-8", "Response data escapes non-ASCII?", "informational",
       "escaped (\\u00eb)" if "\\u00eb" in r.text or "\\u00EB" in r.text else "raw UTF-8", None)

# ---- CP-04 GET latest; raw ':' vs %3A
r_raw = client.get(f"{TAR_API}/{tar_id}")
r_enc = client.get(f"{TAR_API}/{tar_id.replace(':', '%3A')}")
save("02-get-tar-response.json", r_raw.json())
record("CP-04", "GET /TAR/{id} (raw ':' and %3A)", "200 both, version 1",
       f"raw {r_raw.status_code} v{r_raw.json().get('version')}; encoded {r_enc.status_code}", r_raw.status_code == 200 and r_enc.status_code == 200)

# ---- CP-08 on-chain v1 at index 0
c = contract_for(tar_id)
total = c.functions.totalVersions().call()
idx0 = onchain(tar_id, 0)
record("CP-08a", "totalVersions after create", "1", str(total), total == 1)
record("CP-09b", "getChecksum(0) == sha256(JCS(v1))", expected_v1, idx0, idx0 == expected_v1)
record("CP-08b", "contract owner / dataUri", "informational",
       f"owner={c.functions.owner().call()} dataUri={c.functions.dataUri(0).call()} code_bytes={len(w3.eth.get_code(c.address))}", None)

# ---- CP-05 update -> v2 (lifecycle event)
passport_v2 = json.loads(json.dumps(passport_v1))
passport_v2["lifecycleEvents"].append({"type": "REPAIRED", "occurredAt": "2026-12-08T10:00:00Z", "description": {"en": "Leg fastener replaced"}})
body_v2 = jcs(passport_v2)
expected_v2 = sha(body_v2)
t0 = time.monotonic()
r = client.put(f"{TAR_API}/{tar_id}", content=body_v2, headers={"Content-Type": "application/json; charset=utf-8"})
put_secs = round(time.monotonic() - t0, 2)
tar2 = r.json()
save("03-put-tar-response.json", {"status": r.status_code, "seconds": put_secs, "response": tar2})
record("CP-05", "PUT /TAR/{id} -> new version", "201, version 2, same id",
       f"{r.status_code}, version {tar2.get('version')}, same id {tar2.get('id') == tar_id}; {put_secs}s",
       r.status_code == 201 and tar2.get("version") == 2 and tar2.get("id") == tar_id, seconds=put_secs)

# ---- CP-06 historical
h1 = client.get(f"{TAR_API}/version/{tar_id}:1")
h2 = client.get(f"{TAR_API}/version/{tar_id}:2")
raw1 = client.get(f"{TAR_API}/version/raw/{tar_id}:1")
latest = client.get(f"{TAR_API}/{tar_id}").json()
save("04-get-version-1.json", h1.json())
record("CP-06", "version 1 still readable; latest is v2", "200/200, v1 data unchanged, latest v2",
       f"{h1.status_code}/{h2.status_code}, v1 data equal {h1.json().get('data') == passport_v1}, latest v{latest.get('version')}",
       h1.status_code == 200 and h2.status_code == 200 and h1.json().get("data") == passport_v1 and latest.get("version") == 2)
raw_text = raw1.json() if raw1.headers.get("content-type", "").startswith("application/json") else raw1.text
record("CP-06b", "/version/raw returns exact JCS bytes we sent", body_v1.decode()[:60] + "…",
       f"{str(raw_text)[:60]}… equal={raw_text == body_v1.decode()}", raw_text == body_v1.decode())

# ---- CP-07 errors
e404 = client.get(f"{TAR_API}/version/{tar_id}:9")
e400 = client.get(f"{TAR_API}/version/{tar_id}:x")
emiss = client.get(f"{TAR_API}/urn:tar:eip155.31337:0x0000000000000000000000000000000000000001")
save("05-error-responses.json", {"missing_version": [e404.status_code, e404.text], "non_numeric_version": [e400.status_code, e400.text], "missing_tar": [emiss.status_code, emiss.text]})
record("CP-07", "error codes", "missing version 404; bad version 400; missing TAR 404",
       f"{e404.status_code}; {e400.status_code} {e400.text[:60]!r}; {emiss.status_code}",
       e404.status_code == 404 and e400.status_code == 400 and emiss.status_code == 404)

# ---- CP-08 indexing v2
total = c.functions.totalVersions().call()
idx1 = onchain(tar_id, 1)
record("CP-08c", "totalVersions after update", "2", str(total), total == 2)
record("CP-08d", "API version N <-> getChecksum(N-1)", f"idx0={expected_v1[:12]} idx1={expected_v2[:12]}",
       f"idx0={idx0[:12]} idx1={idx1[:12]}", idx0 == expected_v1 and idx1 == expected_v2)
try:
    c.functions.getChecksum(2).call()
    record("CP-08e", "getChecksum(2) reverts", "revert", "no revert", False)
except Exception as ex:  # noqa: BLE001 - evidence capture
    record("CP-08e", "getChecksum(2) reverts", "revert 'TAR: version does not exist'", type(ex).__name__ + ": " + str(ex)[:90], True)

# ---- CP-10 pretty-printed body -> Registry hashes raw bytes?
pretty = json.dumps({"probe": nonce, "b": 1, "a": "ë"}, indent=2, ensure_ascii=False).encode()
r = client.post(TAR_API, content=pretty, headers={"Content-Type": "application/json; charset=utf-8"})
pt = r.json()
reg = pt["checksum"].lower().removeprefix("0x")
record("CP-10", "Registry hash input for NON-canonical body", "sha256(raw body) != sha256(JCS)",
       f"registry={reg[:16]} raw={sha(pretty)[:16]} jcs={sha(jcs(json.loads(pretty)))[:16]} stripped={sha(pretty.strip())[:16]}",
       reg in (sha(pretty), sha(pretty.strip())) and reg != sha(jcs(json.loads(pretty))))
save("06-non-canonical-post.json", {"request_body": pretty.decode(), "response_checksum": pt["checksum"],
                                     "sha256_raw": sha(pretty), "sha256_jcs": sha(jcs(json.loads(pretty)))})

# ---- CP-11 tamper; CP-12 key reorder; unicode
tampered = json.loads(json.dumps(passport_v1)); tampered["product"]["name"]["en"] = "Walnut Dining Table"
record("CP-11a", "changed name -> mismatch", "different", sha(jcs(tampered))[:16] + " vs " + idx0[:16], sha(jcs(tampered)) != idx0)
tampered2 = json.loads(json.dumps(passport_v1)); tampered2["composition"][0]["percentageBasisPoints"] = 9000
record("CP-11b", "changed composition -> mismatch", "different", sha(jcs(tampered2))[:16], sha(jcs(tampered2)) != idx0)
tampered3 = json.loads(json.dumps(passport_v2)); tampered3["lifecycleEvents"][0]["type"] = "INSPECTED"
record("CP-11c", "changed lifecycle event -> mismatch vs v2", "different", sha(jcs(tampered3))[:16], sha(jcs(tampered3)) != idx1)
reordered = dict(reversed(list(passport_v1.items())))
record("CP-12", "reordered keys -> still verifies (JCS)", idx0[:16], sha(jcs(reordered))[:16], sha(jcs(reordered)) == idx0)
# Registry `data` (possibly re-encoded) must still verify after parse+JCS
record("CP-12b", "JCS(parse(GET data)) == on-chain (unicode safe)", idx0[:16], sha(jcs(h1.json()["data"]))[:16], sha(jcs(h1.json()["data"])) == idx0)

# ---- CP-14 profiles (README data initialization, root profile only + record pointing to it)
root_profile = {
    "@context": {"@version": 1.1, "schema": "http://schema.org/",
                 "organization_key": {"@id": "https://gateway.satp.ietf.org/asset_schema_org_key"},
                 "qualities": {"@id": "https://gateway.satp.ietf.org/asset_schema_qualities"}},
    "@id": "https://gateway.satp.ietf.org/asset_schema/",
}
rp = client.post(TAR_API, content=jcs(root_profile), headers={"Content-Type": "application/json"}).json()
rec = client.post(TAR_API, content=jcs({"@context": rp["id"], "type": "ProfileProbe", "n": nonce}), headers={"Content-Type": "application/json"})
save("07-profile-probe.json", {"root_profile_id": rp["id"], "record_status": rec.status_code, "record": rec.json()})
record("CP-14", "profile TAR + record referencing it via @context", "201 / 201", f"{rp.get('version')} / {rec.status_code}", rec.status_code == 201)

# ---- CP-17 concurrency (2 parallel POSTs)
def _post(i: int):
    b = jcs({"concurrencyProbe": nonce, "i": i})
    resp = client.post(TAR_API, content=b, headers={"Content-Type": "application/json"})
    return i, resp.status_code, (resp.json().get("id") if resp.status_code == 201 else resp.text[:120]), sha(b)

with concurrent.futures.ThreadPoolExecutor(2) as ex:
    par = list(ex.map(_post, [1, 2]))
found = client.post(f"{TAR_API}/find", json={"q": f'"concurrencyProbe":"{nonce}"'})
listed = len(found.json()) if found.status_code == 200 else 0
record("CP-17", "2 parallel POSTs", "informational (guide: unsupported)",
       f"statuses={[p[1] for p in par]} distinct_ids={len({p[2] for p in par})} index_entries_found={listed}", None)

# ---- CP-16 reconciliation via /find
fnd = client.post(f"{TAR_API}/find", json={"q": passport_v1["passportId"]})
record("CP-REC", "/find locates TAR by unique passportId (reconciliation)", "200, contains our id",
       f"{fnd.status_code}, ids={[t.get('id') for t in fnd.json()] if fnd.status_code == 200 else fnd.text[:60]}",
       fnd.status_code == 200 and any(t.get("id") == tar_id for t in fnd.json()))

out = ROOT / "contracts" / "examples" / "compellio" / "proof-results.json"
out.write_text(json.dumps({"tar_id": tar_id, "chain_id": chain_id, "registry": REGISTRY, "results": results}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
fails = [r_["test"] for r_ in results if r_["status"] == "FAIL"]
print(f"\nTAR_ID={tar_id}\nFAILED: {fails or 'none'}")
sys.exit(1 if fails else 0)
