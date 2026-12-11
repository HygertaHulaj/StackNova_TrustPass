# ruff: noqa: E501  (long synthetic product texts are kept on one line for readability)
"""Builds the demo-video dataset in ORG-DEMO-03 through the public HTTP API (docs/database/SEED_DATA.md).

Everything goes through the normal path: products are created and published with the same endpoints the web app
uses, so every passport is anchored by the worker in the Compellio Registry and checked on-chain.
All names, issuers and documents are synthetic and labelled as such.

Usage (integrated stack running, `python -m app.scripts.seed` already run):
    python -m app.scripts.demo_showcase [--base http://localhost:8080/api/v1]

Idempotent: a product whose SKU already exists is skipped. Publishes one at a time and stops at the first job that
does not end in SUCCEEDED (FAILED or UNKNOWN are never retried automatically). The password comes from
SEED_DEMO_PASSWORD and is never printed.
"""

import argparse
import base64
import sys
import time
from datetime import UTC, date, datetime, timedelta
from typing import Any

import httpx

from app.core.config import get_settings

EMAIL = "demo@demo-furniture.example"
FACILITY = {"facilityName": "Demo Workshop Hall A", "facilityCity": "Prishtina", "facilityCountry": "XK"}


def synthetic_pdf(title: str) -> bytes:
    """A one-page PDF that states it is a synthetic demo document."""
    lines = [
        title,
        "SYNTHETIC DEMO DOCUMENT - not a real certificate or test report.",
        "Created for the TrustPass proof of concept.",
    ]
    text = (
        "BT /F1 14 Tf 50 780 Td "
        + " ".join(f"({x.replace('(', '[').replace(')', ']')}) Tj 0 -24 Td" for x in lines)
        + " ET"
    )
    objs = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(text)} >>\nstream\n{text}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = b"%PDF-1.4\n"
    offsets = []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{off:010d} 00000 n \n".encode() for off in offsets)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return out


def doc(kind: str, title: str, issuer: str, **extra: Any) -> dict[str, Any]:
    return {
        "documentType": kind,
        "title": title,
        "issuer": issuer,
        "visibility": "PUBLIC",
        "fileName": title.lower().replace(" ", "-").replace("(", "").replace(")", "") + ".pdf",
        "contentBase64": base64.b64encode(synthetic_pdf(title)).decode(),
        **extra,
    }


today = date.today()
LAB = "Demo Testing Lab (synthetic)"
PRODUCTS: list[dict[str, Any]] = [
    {
        "plan": {
            "publish": True,
            "evidence": [
                doc("TEST_REPORT", "Surface durability test (synthetic demo)", LAB, issueDate="2026-11-20"),
                doc(
                    "DECLARATION",
                    "Wood origin declaration (synthetic demo)",
                    "Demo Woodworks Prishtina (synthetic)",
                    issueDate="2026-11-12",
                ),
            ],
            "event_then_v2": {
                "type": "INSPECTED",
                "descriptionEn": "Final quality inspection before delivery: joints, finish and stability checked.",
                "descriptionSq": "Kontrolli përfundimtar i cilësisë para dorëzimit: u kontrolluan nyjet, përfundimi dhe stabiliteti.",
            },
        },
        "body": {
            "sku": "SHOW-TABLE-OAK-01",
            "modelName": "Lisi 180",
            "granularity": "ITEM",
            "serialNumber": "LT180-0042",
            "originCountry": "XK",
            "manufacturedOn": "2026-11-10",
            **FACILITY,
            "weightGrams": 42000,
            "warrantyMonths": 60,
            "sparePartsMonths": 120,
            "attributes": {
                "furnitureType": "TABLE",
                "dimensionsMm": {"width": 1800, "depth": 900, "height": 750},
                "woodSpecies": ["Quercus robur"],
                "surfaceFinish": "Natural oil",
                "disassemblable": True,
                "maxLoadKg": 120,
            },
            "materials": [
                {"materialName": "Solid oak", "percentageBasisPoints": 8800, "originCountry": "XK"},
                {"materialName": "Steel leg brackets", "percentageBasisPoints": 700, "recycledBasisPoints": 4000},
                {"materialName": "Natural oil finish", "percentageBasisPoints": 300},
                {"materialName": "Felt pads", "percentageBasisPoints": 200},
            ],
            "translations": {
                "en": {
                    "productName": "Oak dining table (demo)",
                    "description": "Six-seat dining table in solid oak with a natural oil finish. The legs can be removed for transport and repair.",
                    "careInstructions": "Wipe with a damp cloth. Re-oil the top once a year.",
                    "repairInstructions": "Scratches can be sanded and re-oiled. Replacement leg brackets are available for 10 years.",
                    "recyclingInstructions": "Remove the steel brackets for metal recycling. The oak top is untreated wood and can be reused or recycled as wood.",
                },
                "sq": {
                    "productName": "Tavolinë ngrënieje prej lisi (demo)",
                    "description": "Tavolinë ngrënieje për gjashtë persona prej lisi masiv me përfundim me vaj natyral. Këmbët hiqen për transport dhe riparim.",
                    "careInstructions": "Fshijeni me një leckë të lagur. Lyejeni sipërfaqen me vaj një herë në vit.",
                    "repairInstructions": "Gërvishtjet mund të lëmohen dhe të lyhen përsëri me vaj. Mbajtëset e këmbëve zëvendësohen për 10 vjet.",
                    "recyclingInstructions": "Hiqni mbajtëset e çelikut për riciklimin e metalit. Pllaka prej lisi është dru i patrajtuar dhe mund të ripërdoret ose riciklohet si dru.",
                },
            },
        },
    },
    {
        "plan": {
            "publish": True,
            "evidence": [
                doc(
                    "CERTIFICATE",
                    "Upholstery flammability certificate (synthetic demo)",
                    LAB,
                    certificateNumber="DEMO-FL-2025-118",
                    issueDate=(today - timedelta(days=335)).isoformat(),
                    expiryDate=(today + timedelta(days=30)).isoformat(),
                ),
            ],
        },
        "body": {
            "sku": "SHOW-CHAIR-WAL-01",
            "modelName": "Arra Lounge",
            "granularity": "BATCH",
            "batchNumber": "AL-2026-11",
            "originCountry": "XK",
            "manufacturedOn": "2026-11-18",
            **FACILITY,
            "weightGrams": 14500,
            "warrantyMonths": 36,
            "sparePartsMonths": 84,
            "attributes": {
                "furnitureType": "CHAIR",
                "dimensionsMm": {"width": 720, "depth": 800, "height": 780},
                "woodSpecies": ["Juglans regia"],
                "surfaceFinish": "Hard wax oil",
                "disassemblable": True,
            },
            "materials": [
                {"materialName": "Solid walnut", "percentageBasisPoints": 7000, "originCountry": "XK"},
                {"materialName": "Polyurethane foam", "percentageBasisPoints": 1500},
                {"materialName": "Wool upholstery fabric", "percentageBasisPoints": 1200},
                {"materialName": "Steel screws and fittings", "percentageBasisPoints": 300},
            ],
            "translations": {
                "en": {
                    "productName": "Walnut lounge chair (demo)",
                    "description": "Upholstered lounge chair with a solid walnut frame. The seat cushion and cover can be replaced.",
                    "careInstructions": "Vacuum the fabric regularly. Keep away from direct heat.",
                    "repairInstructions": "The seat cushion and the cover are screwed on and can be replaced separately.",
                    "recyclingInstructions": "Separate the fabric, foam and steel fittings. The walnut frame can be recycled as wood.",
                },
                "sq": {
                    "productName": "Kolltuk prej arre (demo)",
                    "description": "Kolltuk i veshur me kornizë prej arre masive. Jastëku dhe veshja mund të zëvendësohen.",
                    "careInstructions": "Pastrojeni pëlhurën rregullisht me fshesë elektrike. Mbajeni larg nxehtësisë direkte.",
                    "repairInstructions": "Jastëku dhe veshja janë të vidhosura dhe zëvendësohen veçmas.",
                    "recyclingInstructions": "Ndani pëlhurën, sfungjerin dhe pjesët e çelikut. Korniza prej arre riciklohet si dru.",
                },
            },
        },
    },
    {
        "plan": {"publish": True, "evidence": []},
        "body": {
            "sku": "SHOW-SHELF-BEE-01",
            "modelName": "Ahu 5",
            "granularity": "MODEL",
            "originCountry": "XK",
            "manufacturedOn": "2026-10-28",
            **FACILITY,
            "weightGrams": 31000,
            "warrantyMonths": 24,
            "sparePartsMonths": 60,
            "attributes": {
                "furnitureType": "SHELF",
                "dimensionsMm": {"width": 900, "depth": 350, "height": 1900},
                "woodSpecies": ["Fagus sylvatica"],
                "assemblyRequired": True,
                "disassemblable": True,
                "maxLoadKg": 25,
            },
            "materials": [
                {"materialName": "Solid beech", "percentageBasisPoints": 8600, "originCountry": "XK"},
                {"materialName": "Beech plywood back panel", "percentageBasisPoints": 1200},
                {"materialName": "Steel wall brackets", "percentageBasisPoints": 200},
            ],
            "translations": {
                "en": {
                    "productName": "Beech bookshelf (demo)",
                    "description": "Five-shelf bookshelf in solid beech, delivered flat and assembled with dowels and screws.",
                    "careInstructions": "Dust with a dry cloth. Fix the shelf to the wall with the brackets supplied.",
                    "repairInstructions": "Single shelves, dowels and brackets can be ordered and replaced with a screwdriver.",
                    "recyclingInstructions": "Unscrew the brackets for metal recycling. Shelves and back panel can be recycled as wood.",
                },
                "sq": {
                    "productName": "Raft librash prej ahu (demo)",
                    "description": "Raft librash me pesë rafte prej ahu masiv, dorëzohet i çmontuar dhe montohet me kunja dhe vida.",
                    "careInstructions": "Fshini pluhurin me leckë të thatë. Fiksojeni raftin në mur me mbajtëset që vijnë me të.",
                    "repairInstructions": "Raftet e veçanta, kunjat dhe mbajtëset mund të porositen dhe zëvendësohen me kaçavidë.",
                    "recyclingInstructions": "Hiqni mbajtëset për riciklimin e metalit. Raftet dhe paneli i pasmë riciklohen si dru.",
                },
            },
        },
    },
    {
        "plan": {
            "publish": True,
            "evidence": [],
            "revoke": "Demo: model withdrawn, the slat supports were redesigned (synthetic scenario)",
        },
        "body": {
            "sku": "SHOW-BED-PIN-01",
            "modelName": "Pisha 160",
            "granularity": "ITEM",
            "serialNumber": "PB160-0007",
            "originCountry": "XK",
            "manufacturedOn": "2026-10-15",
            **FACILITY,
            "weightGrams": 58000,
            "warrantyMonths": 24,
            "sparePartsMonths": 60,
            "attributes": {
                "furnitureType": "BED",
                "dimensionsMm": {"width": 1680, "depth": 2080, "height": 950},
                "woodSpecies": ["Pinus sylvestris"],
                "assemblyRequired": True,
                "disassemblable": True,
            },
            "materials": [
                {"materialName": "Solid pine", "percentageBasisPoints": 9000, "originCountry": "XK"},
                {"materialName": "Pine slats", "percentageBasisPoints": 800},
                {"materialName": "Steel bolts", "percentageBasisPoints": 200},
            ],
            "translations": {
                "en": {
                    "productName": "Pine bed frame (demo)",
                    "description": "Double bed frame in solid pine.",
                    "repairInstructions": "Slats and bolts can be replaced individually.",
                    "recyclingInstructions": "Remove the steel bolts. The frame and slats can be recycled as wood.",
                },
                "sq": {
                    "productName": "Shtrat prej pishe (demo)",
                    "description": "Kornizë shtrati dopio prej pishe masive.",
                    "repairInstructions": "Dërrasat dhe bulonat zëvendësohen veç e veç.",
                    "recyclingInstructions": "Hiqni bulonat e çelikut. Korniza dhe dërrasat riciklohen si dru.",
                },
            },
        },
    },
    {
        # Left as a complete, unpublished draft so the video can show a live publication
        "plan": {"publish": False, "evidence": []},
        "body": {
            "sku": "SHOW-COFFEE-OAK-01",
            "modelName": "Lisi Low",
            "granularity": "ITEM",
            "serialNumber": "LL-0015",
            "originCountry": "XK",
            "manufacturedOn": "2026-12-01",
            **FACILITY,
            "weightGrams": 16000,
            "warrantyMonths": 60,
            "sparePartsMonths": 120,
            "attributes": {
                "furnitureType": "TABLE",
                "dimensionsMm": {"width": 1100, "depth": 600, "height": 420},
                "woodSpecies": ["Quercus robur"],
                "surfaceFinish": "Natural oil",
                "disassemblable": True,
            },
            "materials": [
                {"materialName": "Solid oak", "percentageBasisPoints": 9500, "originCountry": "XK"},
                {"materialName": "Steel fittings", "percentageBasisPoints": 400},
                {"materialName": "Natural oil finish", "percentageBasisPoints": 100},
            ],
            "translations": {
                "en": {
                    "productName": "Oak coffee table (demo)",
                    "description": "Low coffee table in solid oak.",
                    "careInstructions": "Wipe with a damp cloth. Re-oil once a year.",
                    "repairInstructions": "Dents and scratches can be sanded and re-oiled. Replacement fittings are available for 10 years.",
                    "recyclingInstructions": "Remove the steel fittings. The oak can be reused or recycled as wood.",
                },
                "sq": {
                    "productName": "Tavolinë kafeje prej lisi (demo)",
                    "description": "Tavolinë e ulët kafeje prej lisi masiv.",
                    "careInstructions": "Fshijeni me leckë të lagur. Lyejeni me vaj një herë në vit.",
                    "repairInstructions": "Gropëzat dhe gërvishtjet lëmohen dhe lyhen përsëri me vaj. Pjesët zëvendësuese ofrohen për 10 vjet.",
                    "recyclingInstructions": "Hiqni pjesët e çelikut. Lisi ripërdoret ose riciklohet si dru.",
                },
            },
        },
    },
]


class Api:
    def __init__(self, base: str, password: str) -> None:
        self.c = httpx.Client(base_url=base, timeout=60)
        r = self.c.post("/auth/login", json={"email": EMAIL, "password": password})
        if r.status_code != 200:
            raise SystemExit(f"login failed: HTTP {r.status_code} (run python -m app.scripts.seed first)")
        # The session cookie may be marked Secure; send it explicitly so plain-http localhost works
        self.c.headers["cookie"] = "; ".join(f"{k}={v}" for k, v in r.cookies.items())

    def call(self, method: str, path: str, **kw: Any) -> Any:
        r = self.c.request(method, path, **kw)
        if r.status_code >= 400:
            raise SystemExit(f"{method} {path}: HTTP {r.status_code} {r.text[:300]}")
        return r.json() if r.content else None

    def revision(self, pid: str) -> int:
        return int(self.call("GET", f"/products/{pid}")["draftRevision"])

    def wait(self, job: dict[str, Any], label: str) -> None:
        deadline = time.monotonic() + 180
        while job["status"] in ("QUEUED", "PROCESSING"):
            if time.monotonic() > deadline:
                raise SystemExit(
                    f"{label}: still {job['status']} after 3 minutes; check the worker, do not re-run blindly"
                )
            time.sleep(2)
            job = self.call("GET", f"/publication-jobs/{job['id']}")
        if job["status"] != "SUCCEEDED":
            raise SystemExit(f"{label}: job ended {job['status']}; stopping (no automatic retry)")
        print(f"  {label}: SUCCEEDED, version {job.get('passportVersion')}")

    def publish(self, pid: str, label: str) -> None:
        ready = self.call("GET", f"/products/{pid}/readiness")
        if not ready["ready"]:
            raise SystemExit(f"{label}: not ready: {ready['issues']}")
        self.wait(self.call("POST", f"/products/{pid}/publish", json={"expectedRevision": self.revision(pid)}), label)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8080/api/v1")
    args = ap.parse_args()
    password = get_settings().seed_demo_password
    if len(password) < 12:
        print("Set SEED_DEMO_PASSWORD in .env or the environment.", file=sys.stderr)
        return 2
    api = Api(args.base, password)
    existing = {p["sku"]: p for p in api.call("GET", "/products", params={"pageSize": 100})["items"]}
    for spec in PRODUCTS:
        body = spec["body"]
        sku, plan = body["sku"], spec["plan"]
        if sku in existing and existing[sku]["publicId"]:
            print(f"{sku}: exists, skipped")
            continue
        if sku in existing:
            # Created by an earlier run that stopped before publishing: bring the texts up to date and carry on
            pid = existing[sku]["id"]
            for lang, tr in body["translations"].items():
                api.call(
                    "PUT", f"/products/{pid}/translations/{lang}", json={**tr, "expectedRevision": api.revision(pid)}
                )
            has_docs = bool(api.call("GET", f"/products/{pid}/evidence"))
            print(f"{sku}: exists unpublished, texts updated")
        else:
            pid = api.call("POST", "/products", json=body)["id"]
            has_docs = False
            print(f"{sku}: created")
        for d in [] if has_docs else plan["evidence"]:
            api.call("POST", f"/products/{pid}/evidence", json={**d, "expectedRevision": api.revision(pid)})
        if not plan["publish"]:
            # The video publishes this draft live, so it must pass the readiness check now
            ready = api.call("GET", f"/products/{pid}/readiness")
            if not ready["ready"]:
                raise SystemExit(f"{sku}: draft is not ready to publish: {ready['issues']}")
            print(f"  {sku}: left as an unpublished draft, ready to publish")
            continue
        api.publish(pid, f"{sku} publish")
        if ev := plan.get("event_then_v2"):
            when = datetime.now(UTC).replace(microsecond=0) - timedelta(hours=2)
            api.call(
                "POST",
                f"/products/{pid}/lifecycle-events",
                json={**ev, "occurredAt": when.isoformat(), "expectedRevision": api.revision(pid)},
            )
            api.publish(pid, f"{sku} publish v2")
        if reason := plan.get("revoke"):
            api.wait(api.call("POST", f"/products/{pid}/revoke", json={"reason": reason}), f"{sku} revoke")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
