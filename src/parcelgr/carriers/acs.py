"""ACS, a Greek courier. Tracking numbers are ten digits.

ACS has a JSON API, and its tracking page is a single-page application that calls
it. The API refuses an anonymous request with HTTP 406 Not Acceptable, which looks
like a bad URL but is a missing header: it wants `X-Encrypted-Key`.

That key is not a secret the caller holds. The tracking page carries it as a
`publictoken` attribute on its root element, and the application copies it into
session storage and sends it with every call. So the reader fetches the page,
takes the attribute, and uses it. The value rotates, so it is read on each call
rather than stored.
"""

import json
import re
from typing import Callable

from ..errors import ParcelNotFound, TrackingError
from ..models import Event, Parcel

NAME = "acs"
PAGE = "https://www.acscourier.net/el/track-and-trace/"
API = "https://api.acscourier.net/api/parcels/search/{number}"

_SHAPE = re.compile(r"^\d{10}$")
_TOKEN = re.compile(r'publictoken\s*=\s*"([^"]+)"', re.I)


def matches(number: str) -> bool:
    return bool(_SHAPE.match(number.strip()))


def public_token(page_html: str) -> str:
    """Take the token the tracking page hands its own front end."""
    found = _TOKEN.search(page_html)
    if not found:
        raise TrackingError(
            "could not find the publictoken attribute on the ACS tracking page; "
            "the page's markup has changed"
        )
    return found.group(1)


def parse(body: str, number: str) -> Parcel:
    """Turn the API's JSON into a Parcel."""
    try:
        payload = json.loads(body)
    except ValueError as exc:
        raise TrackingError(f"acs returned something that is not JSON: {exc}") from exc

    items = payload.get("items") or []
    if not items:
        raise ParcelNotFound(f"acs has no parcel {number}")
    item = items[0]

    # ⛔ ACS ANSWERS 200 WITH AN ITEM FOR A PARCEL IT HAS NEVER HEARD OF, so a non-empty `items` is
    # NOT "found". The item carries count 1, shipmentStatusId 0, an empty history, "-" for the
    # destination, and the note "Η αποστολή δεν βρέθηκε". Read as found, that becomes a Parcel with
    # no events, which is far worse than an error: a caller watching it sees a parcel that exists
    # and never moves, for ever.
    # ⚠️ The status id and the empty history decide it, NOT the Greek note, which is wording and
    # may be translated or reworded. This matters most for a ten-digit number that is not ACS's at
    # all: DHL Express waybills are also ten digits, so one passed to track() lands here.
    if not (item.get("statusHistory") or []) and not item.get("shipmentStatusId"):
        raise ParcelNotFound(f"acs has no parcel {number}")

    # The history also lists steps that have NOT happened yet, with no date on them.
    # Only the dated ones are events.
    events = tuple(
        Event(
            at=(step.get("controlPointDate") or "")[:19].replace("T", " "),
            status=(step.get("controlPoint") or "").strip(),
            place=(step.get("controlPointCode") or "").strip(),
        )
        for step in item.get("statusHistory") or []
        if step.get("controlPointDate")
    )

    return Parcel(
        number=number,
        carrier=NAME,
        events=events,
        delivered=bool(item.get("isDelivered")),
        note=(item.get("notes") or "").strip(),
        destination=(item.get("destinationDescription") or "").strip(),
        destination_phone=(item.get("destinationStationTelephoneNumber") or "").strip(),
    )


def track(number: str, fetch: Callable[..., str]) -> Parcel:
    number = number.strip()
    token = public_token(fetch(PAGE))
    body = fetch(API.format(number=number), {
        "X-Encrypted-Key": token,
        "X-Country": "GR",
        "Accept-Language": "el-GR",
        "Referer": PAGE,
        "Origin": "https://www.acscourier.net",
    })
    return parse(body, number)
