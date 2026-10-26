"""The Speedex reader, against a saved page.

The page in the fixture is a parcel that went out for delivery, was not received,
came back to the branch, and went out again. That history is what the ordering bug
below used to corrupt.
"""

import pytest

from parcelgr.carriers import speedex
from parcelgr.errors import ParcelNotFound

from conftest import SPEEDEX_NUMBER


def test_matches_only_its_own_shape():
    assert speedex.matches(SPEEDEX_NUMBER)
    assert not speedex.matches("1234567890")
    assert not speedex.matches("IHB9900011122")


def test_reads_every_event(speedex_page):
    parcel = speedex.parse(speedex_page, SPEEDEX_NUMBER)
    assert parcel.carrier == "speedex"
    assert parcel.number == SPEEDEX_NUMBER
    assert len(parcel.events) == 14


def test_events_are_oldest_first(speedex_page):
    parcel = speedex.parse(speedex_page, SPEEDEX_NUMBER)
    assert parcel.events[0].status == "ΑΝΑΜΟΝΗ ΑΝΑΘΕΣΗΣ ΑΠΟ ΑΠΟΣΤΟΛΕΑ"
    assert parcel.events[0].at.startswith("20/10/2026")
    assert parcel.events[-1].at.startswith("26/10/2026")


def test_each_description_belongs_to_its_own_timestamp(speedex_page):
    """The bug this guards against.

    In the markup the description sits BEFORE the timestamp inside each card, so a
    parser that splits the page on dates pairs every description with the previous
    event. The page then reads as though the parcel failed delivery when it was in
    fact scanned back into the branch, and every other event is wrong too.
    """
    parcel = speedex.parse(speedex_page, SPEEDEX_NUMBER)
    by_time = {(e.at, e.status) for e in parcel.events}
    # The branch return at 17:03 is a store scan, not the routing that came later.
    assert any("17:03" in at and "ΕΙΣΑΓΩΓΗ ΣΕ ΚΑΤΑΣΤΗΜΑ" in status for at, status in by_time)
    # And the routing on the last day is its own event, at its own time.
    assert any("07:41" in at and status == "ΔΡΟΜΟΛΟΓΗΣΗ" for at, status in by_time)


def test_a_branch_event_carries_the_branch_and_its_phone(speedex_page):
    parcel = speedex.parse(speedex_page, SPEEDEX_NUMBER)
    assert "ΟΔΟΣ ΠΑΡΑΔΕΙΓΜΑΤΟΣ 1" in parcel.destination
    assert parcel.destination_phone == "2100000000"


def test_a_parcel_still_moving_is_not_marked_delivered(speedex_page):
    assert speedex.parse(speedex_page, SPEEDEX_NUMBER).delivered is False


def test_a_page_with_no_events_is_a_missing_parcel():
    with pytest.raises(ParcelNotFound):
        speedex.parse("<html><body>no such parcel</body></html>", SPEEDEX_NUMBER)


def test_track_asks_for_the_number_it_was_given(speedex_page):
    asked = []

    def fetch(url, headers=None, timeout=None):
        asked.append(url)
        return speedex_page

    speedex.track(f"  {SPEEDEX_NUMBER}  ", fetch)
    assert asked == [speedex.URL.format(number=SPEEDEX_NUMBER)]
