"""The shared passport contract (contracts/schemas) must accept the shared examples."""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker

from app.integrations.compellio.canonicalize import canonical_bytes, checksum_of

CONTRACTS = Path(__file__).resolve().parents[3] / "contracts"
PASSPORT = json.loads((CONTRACTS / "schemas/passport-v1.schema.json").read_text(encoding="utf-8"))
FURNITURE = json.loads((CONTRACTS / "schemas/furniture-v1.schema.json").read_text(encoding="utf-8"))
EXAMPLES = ["passport-item.json", "passport-batch.json", "passport-model.json"]


def load(name: str) -> dict:  # type: ignore[type-arg]
    return json.loads((CONTRACTS / "examples" / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", EXAMPLES)
def test_example_valid(name: str) -> None:
    doc = load(name)
    Draft202012Validator(PASSPORT, format_checker=FormatChecker()).validate(doc)
    Draft202012Validator(FURNITURE).validate(doc["product"]["categoryAttributes"])
    assert sum(m["percentageBasisPoints"] for m in doc["composition"]) == 10000


@pytest.mark.parametrize("name", EXAMPLES)
def test_example_has_no_floats_and_canonicalises(name: str) -> None:
    doc = load(name)

    def floats(node: object) -> list[float]:
        if isinstance(node, float):
            return [node]
        if isinstance(node, dict):
            return [f for v in node.values() for f in floats(v)]
        if isinstance(node, list):
            return [f for v in node for f in floats(v)]
        return []

    assert floats(doc) == []  # integers only: grams, basis points, mm
    text = canonical_bytes(doc).decode()
    assert checksum_of(doc) == checksum_of(json.loads(text))


def test_rejects_unknown_field_and_bad_country() -> None:
    doc = load("passport-item.json")
    doc["secretCost"] = 100
    doc["product"]["originCountry"] = "Kosovo"
    errors = list(Draft202012Validator(PASSPORT).iter_errors(doc))
    assert len(errors) == 2
