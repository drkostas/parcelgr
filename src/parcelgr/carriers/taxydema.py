"""Taxydema, a Greek courier. Tracking numbers are letters then digits, IHB...

Its track-and-trace page is a small Vue application that calls an undocumented
JSON endpoint, which the reader calls directly. The endpoint answers 404 with a
Greek message when no such parcel exists.

Branch addresses are not in any page's HTML: they are map markers built in the
site's own contact script, one per branch.
"""

import json
import re
import urllib.error
from typing import Callable

from ..errors import ParcelNotFound, TrackingError
from ..models import Event, Parcel

NAME = "taxydema"
URL = "https://www.taxydema.gr/api/track-request/{number}"
REFERER = "https://www.taxydema.gr/track-and-trace.html"

_PREFIX = re.compile(r"^IHB\d{8,16}$", re.I)
_DELIVERED = "ΠΑΡΑΔΟΣΗ ΣΤΟΝ ΠΑΡΑΛΗΠΤΗ"


def matches(number: str) -> bool:
    return bool(_PREFIX.match(number.strip()))


def parse(body: str, number: str) -> Parcel:
    """Turn the endpoint's JSON into a Parcel.

    Each history line is one string, "<timestamp> - <what happened>  - <where>".
    They arrive newest first, and are reversed here so every carrier's events read
    oldest first.
    """
    try:
        payload = json.loads(body)
    except ValueError as exc:
        raise TrackingError(f"taxydema returned something that is not JSON: {exc}") from exc

    if "error" in payload:
        raise ParcelNotFound(payload["error"])

    result = payload.get("result") or {}
    events = []
    for line in reversed(result.get("verticalStatus") or []):
        timestamp, _, rest = line.partition(" - ")
        status, _, place = rest.rpartition(" - ")
        events.append(Event(
            at=timestamp.strip(),
            status=(status or rest).strip(),
            place=place.strip() if status else "",
        ))

    destination = (result.get("info") or {}).get("destinationTo", "").strip()
    delivered = any(_DELIVERED in event.status for event in events) or None
    return Parcel(
        number=number,
        carrier=NAME,
        events=tuple(events),
        delivered=delivered,
        destination=destination,
    )


def track(number: str, fetch: Callable[..., str]) -> Parcel:
    number = number.strip()
    try:
        body = fetch(URL.format(number=number), {"Referer": REFERER})
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise ParcelNotFound(f"taxydema has no parcel {number}") from exc
        raise TrackingError(f"taxydema answered HTTP {exc.code} for {number}") from exc
    return parse(body, number)
