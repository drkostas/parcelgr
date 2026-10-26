"""The Taxydema reader, against a saved response.

The fixture is a parcel the recipient asked to collect from the branch, which is
why its newest lines are a failed delivery followed by a hold.
"""

import urllib.error

import pytest

from parcelgr.carriers import taxydema
from parcelgr.errors import ParcelNotFound, TrackingError

from conftest import TAXYDEMA_NUMBER


def test_matches_only_its_own_shape():
    assert taxydema.matches(TAXYDEMA_NUMBER)
    assert not taxydema.matches("1234567890")
    assert not taxydema.matches("JJD014600099900011122")


def test_reads_the_history_oldest_first(taxydema_body):
    parcel = taxydema.parse(taxydema_body, TAXYDEMA_NUMBER)
    assert parcel.carrier == "taxydema"
    assert len(parcel.events) == 10
    assert parcel.events[0].at < parcel.events[-1].at


def test_splits_each_line_into_time_description_and_place(taxydema_body):
    parcel = taxydema.parse(taxydema_body, TAXYDEMA_NUMBER)
    newest = parcel.events[-1]
    assert newest.at == "2026-10-20 16:24:00"
    assert "HOLD" in newest.status
    assert newest.place.endswith("ΤΧ")


def test_names_the_destination(taxydema_body):
    assert taxydema.parse(taxydema_body, TAXYDEMA_NUMBER).destination == "ΑΝΘΟΥΠΟΛΗ ΑΘΗΝΑ"


def test_a_parcel_still_held_is_not_marked_delivered(taxydema_body):
    assert taxydema.parse(taxydema_body, TAXYDEMA_NUMBER).delivered is None


def test_an_error_body_is_a_missing_parcel(taxydema_missing):
    with pytest.raises(ParcelNotFound):
        taxydema.parse(taxydema_missing, TAXYDEMA_NUMBER)


def test_a_body_that_is_not_json_is_a_tracking_error():
    with pytest.raises(TrackingError):
        taxydema.parse("<html>maintenance</html>", TAXYDEMA_NUMBER)


def test_http_404_becomes_a_missing_parcel():
    def fetch(url, headers=None, timeout=None):
        raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

    with pytest.raises(ParcelNotFound):
        taxydema.track(TAXYDEMA_NUMBER, fetch)


def test_another_http_error_stays_a_tracking_error():
    def fetch(url, headers=None, timeout=None):
        raise urllib.error.HTTPError(url, 503, "Service Unavailable", {}, None)

    with pytest.raises(TrackingError) as raised:
        taxydema.track(TAXYDEMA_NUMBER, fetch)
    assert "503" in str(raised.value)
