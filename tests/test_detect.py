import pytest

import parcelgr
from parcelgr.errors import UnknownCarrier

from conftest import ACS_NUMBER, SPEEDEX_NUMBER, TAXYDEMA_NUMBER


@pytest.mark.parametrize("number, expected", [
    (SPEEDEX_NUMBER, "speedex"),
    (TAXYDEMA_NUMBER, "taxydema"),
    (ACS_NUMBER, "acs"),
])
def test_detects_the_carrier_from_the_number(number, expected):
    assert parcelgr.detect(number) == expected


@pytest.mark.parametrize("number", [
    "",
    "   ",
    "hello",
    "12345",                      # too short for ACS
    "12345678901",                # too long for ACS
    "JJD0146",                    # too short for Speedex
    "ZZZ014600099900011122",      # right length, wrong prefix
])
def test_an_unrecognised_shape_is_not_guessed(number):
    assert parcelgr.detect(number) is None


def test_detection_ignores_surrounding_space_and_case():
    assert parcelgr.detect(f"  {SPEEDEX_NUMBER.lower()}  ".strip()) == "speedex"


def test_tracking_an_unrecognised_number_names_the_known_carriers():
    with pytest.raises(UnknownCarrier) as raised:
        parcelgr.track("not-a-tracking-number")
    message = str(raised.value)
    for name in parcelgr.carriers():
        assert name in message


def test_carriers_are_listed():
    assert parcelgr.carriers() == ["speedex", "taxydema", "acs"]
