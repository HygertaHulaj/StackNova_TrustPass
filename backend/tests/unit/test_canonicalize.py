import json

import pytest

from app.integrations.compellio.canonicalize import canonical_bytes, checksum_of, normalize_checksum


def test_keys_sorted_and_no_whitespace() -> None:
    assert canonical_bytes({"b": 1, "a": [2, {"d": 1, "c": 2}]}) == b'{"a":[2,{"c":2,"d":1}],"b":1}'


def test_albanian_unicode_is_raw_utf8_not_escaped() -> None:
    assert canonical_bytes({"sq": "Zëvendësoni çdo pjesë"}) == '{"sq":"Zëvendësoni çdo pjesë"}'.encode()


@pytest.mark.parametrize(
    ("value", "expected"),
    [(1.0, b"1"), (1e21, b"1e+21"), (0.000001, b"0.000001"), (-0.0, b"0"), (123456789, b"123456789")],
)
def test_rfc8785_number_serialisation(value: float, expected: bytes) -> None:
    assert canonical_bytes(value) == expected


def test_rfc8785_string_escapes() -> None:
    # RFC 8785 §3.2.2.2: control chars as \uXXXX lowercase, '/' not escaped
    assert canonical_bytes('\u000f/"') == b'"\\u000f/\\""'


def test_key_order_does_not_change_checksum() -> None:
    a = {"product": {"name": "Tavolinë", "sku": "X"}, "v": 1}
    b = json.loads('{"v":1,"product":{"sku":"X","name":"Tavolinë"}}')
    assert checksum_of(a) == checksum_of(b)


def test_matches_phase1_registry_observation() -> None:
    # Registry checksum for the pretty-printed CP-10 body equalled sha256(raw); JCS differs
    pretty = json.dumps({"b": 1, "a": "ë"}, indent=2, ensure_ascii=False).encode()
    import hashlib

    assert hashlib.sha256(pretty).hexdigest() != checksum_of(json.loads(pretty))


def test_normalize_checksum() -> None:
    assert normalize_checksum("0xABCDEF") == "abcdef"
    assert normalize_checksum(bytes.fromhex("abcdef")) == "abcdef"
