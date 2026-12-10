"""track(), track_all() and the command line."""

import urllib.error

import pytest

import parcelgr
from parcelgr.cli import main
from parcelgr.errors import ParcelNotFound, TrackingError, UnknownCarrier

from conftest import ACS_NUMBER, SPEEDEX_NUMBER, TAXYDEMA_NUMBER


def test_track_routes_each_number_to_its_own_reader(canned):
    for number, carrier in [(SPEEDEX_NUMBER, "speedex"),
                            (TAXYDEMA_NUMBER, "taxydema"),
                            (ACS_NUMBER, "acs")]:
        assert parcelgr.track(number, fetch=canned).carrier == carrier


def test_the_carrier_can_be_given_instead_of_detected(canned):
    parcel = parcelgr.track(SPEEDEX_NUMBER, carrier="speedex", fetch=canned)
    assert parcel.carrier == "speedex"


def test_an_unknown_carrier_name_is_refused(canned):
    with pytest.raises(UnknownCarrier):
        parcelgr.track(SPEEDEX_NUMBER, carrier="dhl", fetch=canned)


def test_track_all_keeps_the_order_it_was_given(canned):
    numbers = [TAXYDEMA_NUMBER, ACS_NUMBER, SPEEDEX_NUMBER]
    assert [p.carrier for p in parcelgr.track_all(numbers, fetch=canned)] == \
        ["taxydema", "acs", "speedex"]


def test_one_bad_number_does_not_hide_the_others(canned):
    results = list(parcelgr.track_all(["nonsense", SPEEDEX_NUMBER], fetch=canned))
    assert isinstance(results[0], UnknownCarrier)
    assert results[1].carrier == "speedex"


def test_last_is_the_newest_event(canned):
    parcel = parcelgr.track(SPEEDEX_NUMBER, fetch=canned)
    assert parcel.last is parcel.events[-1]


def test_a_parcel_with_no_events_has_no_last():
    assert parcelgr.Parcel(number="x", carrier="y").last is None


def test_a_parcel_is_immutable(canned):
    parcel = parcelgr.track(ACS_NUMBER, fetch=canned)
    with pytest.raises(Exception):
        parcel.number = "changed"


def test_errors_share_one_base():
    for error in (UnknownCarrier, ParcelNotFound):
        assert issubclass(error, TrackingError)


def test_cli_prints_each_parcel(capsys, monkeypatch, canned):
    monkeypatch.setattr("parcelgr.cli.track_all",
                        lambda numbers, **kw: parcelgr.track_all(numbers, fetch=canned))
    assert main([SPEEDEX_NUMBER, ACS_NUMBER]) == 0
    out = capsys.readouterr().out
    assert SPEEDEX_NUMBER in out and "[speedex]" in out
    assert ACS_NUMBER in out and "[acs]" in out


def test_cli_json_is_parseable(capsys, monkeypatch, canned):
    import json
    monkeypatch.setattr("parcelgr.cli.track_all",
                        lambda numbers, **kw: parcelgr.track_all(numbers, fetch=canned))
    assert main([TAXYDEMA_NUMBER, "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload[0]["carrier"] == "taxydema"
    assert payload[0]["events"]


def test_cli_reports_a_bad_number_and_exits_nonzero(capsys, monkeypatch, canned):
    monkeypatch.setattr("parcelgr.cli.track_all",
                        lambda numbers, **kw: parcelgr.track_all(numbers, fetch=canned))
    assert main(["nonsense"]) == 1
    assert "nonsense" in capsys.readouterr().err


def test_cli_lists_the_carriers(capsys):
    assert main(["--carriers"]) == 0
    assert capsys.readouterr().out.split() == parcelgr.carriers()


def test_cli_with_no_arguments_shows_help(capsys):
    assert main([]) == 2
    assert "tracking number" in capsys.readouterr().out


def _answers_http(status, then=None):
    """A fetcher whose carrier answers with an HTTP error status. With `then`, a URL
    it does not fail on is answered by that fetcher instead."""
    def fetch(url, headers=None, timeout=None):
        if then is not None and "acscourier.net" not in url and "taxydema" not in url:
            return then(url, headers, timeout)
        raise urllib.error.HTTPError(url, status, "status from the carrier", None, None)
    return fetch


def test_a_carrier_down_with_a_server_error_is_a_tracking_error():
    # The site answering 500 is the case a caller most needs to tell apart from a
    # bug: it must arrive as TrackingError, not as urllib's own exception.
    with pytest.raises(TrackingError) as caught:
        parcelgr.track(ACS_NUMBER, fetch=_answers_http(500))
    assert not isinstance(caught.value, urllib.error.HTTPError)
    assert "HTTP 500" in str(caught.value)
    assert isinstance(caught.value.__cause__, urllib.error.HTTPError)


def test_a_carrier_down_does_not_hide_the_others(canned):
    results = list(parcelgr.track_all([ACS_NUMBER, SPEEDEX_NUMBER],
                                      fetch=_answers_http(503, then=canned)))
    assert isinstance(results[0], TrackingError) and "HTTP 503" in str(results[0])
    assert results[1].carrier == "speedex"


def test_a_status_the_reader_reads_keeps_its_meaning():
    # The near miss: taxydema reads 404 as "no such parcel", and the general rule
    # must not turn that into a plain TrackingError.
    with pytest.raises(ParcelNotFound):
        parcelgr.track(TAXYDEMA_NUMBER, fetch=_answers_http(404))
