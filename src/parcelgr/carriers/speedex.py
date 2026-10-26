"""Speedex, a Greek courier. Tracking numbers look like JJD0146...

Speedex publishes no API. Its track-and-trace page renders the whole history
server side, so the reader asks for the page and parses it.

The one trap worth knowing: in each timeline card the DESCRIPTION comes BEFORE the
timestamp in the markup. A parser that splits the page on dates attributes every
description to the previous event, which silently shifts the whole history by one
and can turn "back in the store" into "delivery failed". Parse by card.
"""

import re
from typing import Callable, Tuple

from ..errors import ParcelNotFound
from ..models import Event, Parcel

NAME = "speedex"
URL = "https://speedex.gr/speedex/NewTrackAndTrace.aspx?number={number}"

_PREFIX = re.compile(r"^JJD\d{15,22}$", re.I)
_CARD = re.compile(r'<div class="card-header">(.*?)</div>', re.S)
_TITLE = re.compile(r'card-title"[^>]*>(.*?)</h4>', re.S)
_SUBTITLE = re.compile(r'card-subtitle[^>]*>(.*?)</p>', re.S)
_TAG = re.compile(r"<[^>]+>")
_SPACE = re.compile(r"\s+")

_DELIVERED = "ΠΑΡΑΔΟΘΗΚΕ"


def matches(number: str) -> bool:
    return bool(_PREFIX.match(number.strip()))


def _text(fragment: str) -> str:
    return _SPACE.sub(" ", _TAG.sub(" ", fragment).replace("&nbsp;", " ")).strip()


def parse(html: str, number: str) -> Parcel:
    """Turn a fetched Speedex page into a Parcel."""
    events = []
    destination = ""
    destination_phone = ""
    for card in _CARD.findall(html):
        title = _TITLE.search(card)
        status = _text(title.group(1)) if title else ""
        parts = [p for p in (_text(s) for s in _SUBTITLE.findall(card)) if p]
        # The first subtitle is the timestamp, the second the place. A card logged at
        # a branch carries that branch's address and telephone as further subtitles.
        at = parts[0] if parts else ""
        place = parts[1].lstrip(", ").strip() if len(parts) > 1 else ""
        if len(parts) > 2:
            destination = parts[1].strip().rstrip(",")
            for extra in parts[2:]:
                digits = re.sub(r"\D", "", extra)
                if len(digits) == 10:
                    destination_phone = digits
        events.append(Event(at=at, status=status, place=place))

    if not events:
        raise ParcelNotFound(f"speedex has no parcel {number}")

    delivered = any(_DELIVERED in event.status for event in events)
    return Parcel(
        number=number,
        carrier=NAME,
        events=tuple(events),
        delivered=delivered,
        destination=destination,
        destination_phone=destination_phone,
    )


def track(number: str, fetch: Callable[..., str]) -> Parcel:
    return parse(fetch(URL.format(number=number.strip())), number.strip())
