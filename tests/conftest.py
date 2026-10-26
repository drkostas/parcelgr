"""Saved responses, and a fetcher that serves them instead of the network.

Every tracking number and place name in the fixtures is invented. No test reaches
a carrier, so the suite is deterministic and runs offline.
"""

import pathlib

import pytest

FIXTURES = pathlib.Path(__file__).parent / "fixtures"

SPEEDEX_NUMBER = "JJD014600099900011122"
TAXYDEMA_NUMBER = "IHB9900011122"
ACS_NUMBER = "1234567890"


def fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


@pytest.fixture
def speedex_page():
    return fixture("speedex_in_transit.html")


@pytest.fixture
def taxydema_body():
    return fixture("taxydema_held.json")


@pytest.fixture
def taxydema_missing():
    return fixture("taxydema_not_found.json")


@pytest.fixture
def acs_body():
    return fixture("acs_at_branch.json")


@pytest.fixture
def acs_missing():
    return fixture("acs_not_found.json")


@pytest.fixture
def acs_page():
    return fixture("acs_token_page.html")


@pytest.fixture
def canned(acs_page):
    """A fetcher that answers from the fixtures, and records what was asked.

    It is passed to track() as `fetch`, which is the only way the readers reach
    the outside, so a test that uses it cannot touch the network by accident.
    """
    class Canned:
        def __init__(self):
            self.calls = []

        def __call__(self, url, headers=None, timeout=None):
            self.calls.append((url, headers or {}))
            if "acscourier.net/el/track-and-trace" in url:
                return acs_page
            if "api.acscourier.net" in url:
                return fixture("acs_at_branch.json")
            if "taxydema.gr/api" in url:
                return fixture("taxydema_held.json")
            if "speedex.gr" in url:
                return fixture("speedex_in_transit.html")
            raise AssertionError(f"a reader asked for an unexpected URL: {url}")

    return Canned()
