from typing import Any

from fastapi.testclient import TestClient

P = "/api/v1/products"

READY: dict[str, Any] = {
    "sku": "TBL-100",
    "modelName": "Walnut table",
    "granularity": "BATCH",
    "batchNumber": "B-2026-11",
    "originCountry": "XK",
    "manufacturedOn": "2026-11-20",
    "facilityName": "Hall B",
    "facilityCity": "Peja",
    "facilityCountry": "XK",
    "weightGrams": 32000,
    "warrantyMonths": 24,
    "attributes": {"furnitureType": "TABLE", "dimensionsMm": {"width": 1800, "depth": 900, "height": 750}},
    "materials": [
        {"materialName": "Walnut", "percentageBasisPoints": 9000},
        {"materialName": "Steel", "percentageBasisPoints": 1000, "recycledBasisPoints": 3000},
    ],
    "translations": {
        "sq": {
            "productName": "Tavolinë arre",
            "repairInstructions": "Lyeni me vaj çdo vit.",
            "recyclingInstructions": "Ndani metalin nga druri.",
        }
    },
}


def create(c: TestClient, **over: Any) -> dict[str, Any]:
    r = c.post(P, json={**READY, **over})
    assert r.status_code == 201, r.text
    return r.json()  # type: ignore[no-any-return]


def test_create_get_and_ready(editor: TestClient) -> None:
    p = create(editor)
    assert p["draftRevision"] == 1 and p["status"] == "DRAFT" and p["compositionTotalBasisPoints"] == 10000
    assert [m["position"] for m in p["materials"]] == [0, 1]
    got = editor.get(f"{P}/{p['id']}").json()
    assert got == p
    r = editor.get(f"{P}/{p['id']}/readiness").json()
    assert r == {"ready": True, "issues": []}


def test_minimal_draft_is_saveable_but_not_ready(owner: TestClient) -> None:
    r = owner.post(P, json={"sku": "MIN-1"})
    assert r.status_code == 201
    codes = {i["code"] for i in owner.get(f"{P}/{r.json()['id']}/readiness").json()["issues"]}
    assert {"NAME_MISSING", "ORIGIN_MISSING", "COMPOSITION_EMPTY", "SERIAL_REQUIRED", "REPAIR_MISSING"} <= codes


def test_composition_over_100_rejected(owner: TestClient) -> None:
    r = owner.post(
        P,
        json={
            **READY,
            "materials": [
                {"materialName": "Oak", "percentageBasisPoints": 9000},
                {"materialName": "Glue", "percentageBasisPoints": 1001},
            ],
        },
    )
    assert r.status_code == 422


def test_composition_under_100_not_ready(owner: TestClient) -> None:
    p = create(owner, materials=[{"materialName": "Oak", "percentageBasisPoints": 9950}])
    issues = owner.get(f"{P}/{p['id']}/readiness").json()["issues"]
    assert any(i["code"] == "COMPOSITION_NOT_100" and "99.5" in i["message"] for i in issues)


def test_validation_rejects_bad_values(owner: TestClient) -> None:
    for bad in (
        {"originCountry": "xk"},
        {"gtin": "123"},
        {"weightGrams": 0},
        {"manufacturedOn": "2999-01-01"},
        {"sku": ""},
        {"granularity": "PALLET"},
    ):
        assert owner.post(P, json={**READY, **bad}).status_code == 422, bad


def test_unicode_is_nfc_normalised(owner: TestClient) -> None:
    decomposed = "Tavoline\u0308"  # e + combining diaeresis
    p = create(owner, translations={"sq": {"productName": decomposed}})
    assert p["translations"][0]["productName"] == "Tavolinë"


def test_duplicate_sku_conflict(owner: TestClient) -> None:
    create(owner)
    r = owner.post(P, json=READY)
    assert r.status_code == 409 and r.json()["code"] == "duplicate_sku"


def test_same_sku_allowed_in_other_org(owner: TestClient, owner2: TestClient) -> None:
    create(owner)
    create(owner2)


def test_patch_bumps_revision_and_detects_conflict(owner: TestClient, editor: TestClient) -> None:
    p = create(owner)
    r = editor.patch(f"{P}/{p['id']}", json={"expectedRevision": 1, "weightGrams": 31000})
    assert r.status_code == 200 and r.json()["draftRevision"] == 2 and r.json()["weightGrams"] == 31000
    assert r.json()["modelName"] == "Walnut table"  # untouched fields keep their values
    stale = owner.patch(f"{P}/{p['id']}", json={"expectedRevision": 1, "warrantyMonths": 12})
    assert stale.status_code == 409 and stale.json()["code"] == "revision_conflict"
    assert stale.json()["currentRevision"] == 2


def test_patch_null_clears_optional_field(owner: TestClient) -> None:
    p = create(owner)
    r = owner.patch(f"{P}/{p['id']}", json={"expectedRevision": 1, "gtin": None, "modelName": None})
    assert r.status_code == 200 and r.json()["modelName"] is None
    assert owner.patch(f"{P}/{p['id']}", json={"expectedRevision": 2, "sku": None}).status_code == 422


def test_replace_materials_and_translation(owner: TestClient) -> None:
    p = create(owner)
    r = owner.put(
        f"{P}/{p['id']}/materials",
        json={"expectedRevision": 1, "materials": [{"materialName": "Beech", "percentageBasisPoints": 10000}]},
    )
    assert r.status_code == 200 and r.json()["draftRevision"] == 2 and len(r.json()["materials"]) == 1
    r = owner.put(f"{P}/{p['id']}/translations/en", json={"expectedRevision": 2, "productName": "Beech table"})
    assert r.status_code == 200 and {t["language"] for t in r.json()["translations"]} == {"en", "sq"}
    assert owner.put(f"{P}/{p['id']}/translations/de", json={"expectedRevision": 3}).status_code == 422


def test_other_org_gets_404_everywhere(owner: TestClient, owner2: TestClient) -> None:
    p = create(owner)
    pid = p["id"]
    assert owner2.get(f"{P}/{pid}").status_code == 404
    assert owner2.get(f"{P}/{pid}/readiness").status_code == 404
    assert owner2.patch(f"{P}/{pid}", json={"expectedRevision": 1, "weightGrams": 1}).status_code == 404
    assert owner2.put(f"{P}/{pid}/materials", json={"expectedRevision": 1, "materials": []}).status_code == 404
    assert owner2.delete(f"{P}/{pid}").status_code == 404
    assert all(i["id"] != pid for i in owner2.get(P).json()["items"])
    assert owner.get(f"{P}/{pid}").json()["draftRevision"] == 1  # nothing changed


def test_viewer_can_read_but_not_write(owner: TestClient, viewer: TestClient) -> None:
    p = create(owner)
    assert viewer.get(f"{P}/{p['id']}").status_code == 200
    assert viewer.post(P, json={**READY, "sku": "V-1"}).status_code == 403
    r = viewer.patch(f"{P}/{p['id']}", json={"expectedRevision": 1, "weightGrams": 1})
    assert r.status_code == 403 and r.json()["code"] == "forbidden_role"
    assert viewer.delete(f"{P}/{p['id']}").status_code == 403


def test_unauthenticated_gets_401(anon: TestClient) -> None:
    assert anon.get(P).status_code == 401
    assert anon.post(P, json=READY).status_code == 401


def test_archive_then_read_only(owner: TestClient) -> None:
    p = create(owner)
    assert owner.delete(f"{P}/{p['id']}").status_code == 204
    got = owner.get(f"{P}/{p['id']}").json()
    assert got["status"] == "ARCHIVED"
    r = owner.patch(f"{P}/{p['id']}", json={"expectedRevision": got["draftRevision"], "weightGrams": 5})
    assert r.status_code == 409 and r.json()["code"] == "product_archived"


def test_list_search_filter_paginate(owner: TestClient) -> None:
    for i in range(3):
        create(owner, sku=f"TBL-{i}")
    page = owner.get(P, params={"pageSize": 2}).json()
    assert page["total"] == 4 and len(page["items"]) == 2  # 3 + seeded demo chair
    assert owner.get(P, params={"q": "dining"}).json()["total"] == 1  # matches translated name
    assert owner.get(P, params={"q": "tbl-1"}).json()["total"] == 1
    assert owner.get(P, params={"q": "%"}).json()["total"] == 0  # wildcard is escaped
    assert owner.get(P, params={"status": "ARCHIVED"}).json()["total"] == 0
    item = owner.get(P, params={"q": "TBL-0"}).json()["items"][0]
    assert item["name"] == {"sq": "Tavolinë arre"} and item["compositionTotalBasisPoints"] == 10000


def test_dashboard_summary(owner: TestClient, owner2: TestClient) -> None:
    create(owner)
    s = owner.get("/api/v1/dashboard/summary").json()
    assert s == {"totalProducts": 2, "draftProducts": 2, "archivedProducts": 0, "draftsReadyToPublish": 2}
    assert owner2.get("/api/v1/dashboard/summary").json()["totalProducts"] == 0


def test_invalid_attributes_reported_by_readiness(owner: TestClient) -> None:
    p = create(owner, attributes={"furnitureType": "SPACESHIP", "dimensionsMm": {"width": 1, "depth": 1, "height": 1}})
    issues = owner.get(f"{P}/{p['id']}/readiness").json()["issues"]
    assert [i["field"] for i in issues] == ["attributes.furnitureType"]
