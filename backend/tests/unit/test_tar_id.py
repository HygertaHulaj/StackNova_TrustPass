import pytest

from app.integrations.compellio.exceptions import InvalidTarId
from app.integrations.compellio.tar_id import TarId


def test_parse_observed_format() -> None:
    t = TarId.parse("urn:tar:eip155.31337:0x5fbdb2315678afecb367f032d93f642f64180aa3")
    assert t.chain_id == 31337
    assert t.contract_address == "0x5fbdb2315678afecb367f032d93f642f64180aa3"


def test_parse_guide_format_without_0x_and_uppercase() -> None:
    t = TarId.parse("urn:tar:eip155.127823:5FBDB2315678AFECB367F032D93F642F64180AA3")
    assert str(t) == "urn:tar:eip155.127823:0x5fbdb2315678afecb367f032d93f642f64180aa3"


@pytest.mark.parametrize("bad", ["", "urn:tar:eip155.31337:0x123", "urn:tar:cosmos.1:0x" + "a" * 40, "0x" + "a" * 40])
def test_rejects_invalid(bad: str) -> None:
    with pytest.raises(InvalidTarId):
        TarId.parse(bad)
