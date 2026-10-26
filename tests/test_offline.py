"""The suite must never reach a carrier.

If a reader ever calls the real fetcher by default in a test, this fails loudly
rather than leaving a flaky, network-dependent suite behind.
"""

import pytest

import parcelgr
from parcelgr import http


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("a test tried to reach the network")

    monkeypatch.setattr(http.urllib.request, "urlopen", refuse)


def test_parsing_needs_no_network(speedex_page, taxydema_body, acs_body):
    from parcelgr.carriers import acs, speedex, taxydema
    assert speedex.parse(speedex_page, "JJD014600099900011122").events
    assert taxydema.parse(taxydema_body, "IHB9900011122").events
    assert acs.parse(acs_body, "1234567890").events


def test_detection_needs_no_network():
    assert parcelgr.detect("1234567890") == "acs"


def test_the_real_fetcher_wraps_a_failure_as_a_tracking_error():
    with pytest.raises(parcelgr.TrackingError):
        http.get("https://example.invalid/")
