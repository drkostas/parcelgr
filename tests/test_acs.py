"""The ACS reader, against a saved response.

ACS needs a header whose value lives on its own tracking page, so the reader makes
two calls: the page for the token, then the API. Both are checked here.
"""

import pytest

from parcelgr.carriers import acs
from parcelgr.errors import ParcelNotFound, TrackingError

from conftest import ACS_NUMBER


def test_matches_only_its_own_shape():
    assert acs.matches(ACS_NUMBER)
    assert not acs.matches("123456789")
    assert not acs.matches("12345678901")
    assert not acs.matches("JJD014600099900011122")


def test_takes_the_token_off_the_page(acs_page):
    assert acs.public_token(acs_page) == "X" * 40


def test_a_page_without_the_token_says_the_markup_changed():
    with pytest.raises(TrackingError) as raised:
        acs.public_token("<html><body><app-root></app-root></body></html>")
    assert "publictoken" in str(raised.value)


def test_reads_the_dated_history(acs_body):
    parcel = acs.parse(acs_body, ACS_NUMBER)
    assert parcel.carrier == "acs"
    assert len(parcel.events) == 3
    assert parcel.events[0].status == "Παραλαβή αποστολής"


def test_steps_that_have_not_happened_are_not_events(acs_body):
    """ACS lists the remaining steps with no date. Those are a plan, not history."""
    parcel = acs.parse(acs_body, ACS_NUMBER)
    assert all(event.at for event in parcel.events)
    assert not any("Παραδόθηκε" == event.status for event in parcel.events)


def test_carries_the_note_and_the_branch(acs_body):
    parcel = acs.parse(acs_body, ACS_NUMBER)
    assert "κατάστημα προορισμού" in parcel.note
    assert parcel.destination == "ACS Αθήνα"
    assert parcel.destination_phone == "2100000001"


def test_an_undelivered_parcel_says_so(acs_body):
    assert acs.parse(acs_body, ACS_NUMBER).delivered is False


def test_an_empty_result_is_a_missing_parcel():
    with pytest.raises(ParcelNotFound):
        acs.parse('{"count": 0, "items": []}', ACS_NUMBER)


def test_an_item_for_a_parcel_acs_never_heard_of_is_also_missing(acs_missing):
    """ACS answers 200 with count 1 and an item, for a number it has no parcel for.

    Read as found, that becomes a Parcel with no events: a caller watching it sees something that
    exists and never moves, for ever, which is worse than an error. The empty history and the zero
    status id decide it, not the Greek note, which is wording.
    """
    with pytest.raises(ParcelNotFound):
        acs.parse(acs_missing, "9999999999")


def test_a_real_parcel_is_not_mistaken_for_a_missing_one(acs_body):
    """The guard must not fire on a parcel that genuinely has history."""
    assert acs.parse(acs_body, ACS_NUMBER).events


def test_track_fetches_the_page_before_the_api(canned):
    acs.track(ACS_NUMBER, canned)
    urls = [url for url, _ in canned.calls]
    assert "track-and-trace" in urls[0]
    assert "api.acscourier.net" in urls[1]


def test_track_sends_the_token_as_the_header_the_api_wants(canned):
    acs.track(ACS_NUMBER, canned)
    _, headers = canned.calls[1]
    assert headers["X-Encrypted-Key"] == "X" * 40
