"""Ask a courier where a parcel is, without knowing which courier it is.

    >>> import parcelgr
    >>> parcel = parcelgr.track("1234567890")
    >>> parcel.carrier
    'acs'
    >>> parcel.last.status
    'Delivered'

The carrier is told from the shape of the tracking number, so a caller holding a
mixed list of numbers does not have to sort them first:

    >>> for parcel in parcelgr.track_all(["JJD014600099900011122", "IHB9900011122"]):
    ...     print(parcel.carrier, parcel.last.status)

There is no watchlist inside the package. Numbers are the caller's data, passed
in; where they are stored is the caller's business.
"""

from typing import Callable, Iterable, Iterator, List, Optional, Union

from .carriers import READERS
from .errors import ParcelNotFound, TrackingError, UnknownCarrier
from .http import get
from .models import Event, Parcel

__all__ = [
    "track", "track_all", "detect", "carriers",
    "Parcel", "Event",
    "TrackingError", "UnknownCarrier", "ParcelNotFound",
]

__version__ = "0.1.0"


def carriers() -> List[str]:
    """The carriers this version can read, by name."""
    return [reader.NAME for reader in READERS]


def detect(number: str) -> Optional[str]:
    """Name the carrier whose numbers look like this one, or None.

    Shapes do not overlap today. If two carriers ever claim the same shape, the
    first reader in the list wins and the caller can override with track(carrier=).
    """
    for reader in READERS:
        if reader.matches(number):
            return reader.NAME
    return None


def _reader(name: str):
    for reader in READERS:
        if reader.NAME == name:
            return reader
    raise UnknownCarrier(f"no reader named {name!r}; known carriers are {', '.join(carriers())}")


def track(
    number: str,
    carrier: Optional[str] = None,
    fetch: Callable[..., str] = get,
) -> Parcel:
    """Fetch one parcel's history.

    Pass `carrier` to skip detection, and `fetch` to supply responses yourself,
    which is how the tests run without a network.

    Raises UnknownCarrier when no reader recognises the number, ParcelNotFound
    when the carrier says it has no such parcel, and TrackingError otherwise.
    """
    number = number.strip()
    name = carrier or detect(number)
    if name is None:
        raise UnknownCarrier(
            f"no carrier recognises {number!r}; known carriers are {', '.join(carriers())}"
        )
    return _reader(name).track(number, fetch)


def track_all(
    numbers: Iterable[Union[str, "tuple"]],
    fetch: Callable[..., str] = get,
) -> Iterator[Union[Parcel, TrackingError]]:
    """Fetch several parcels, yielding a Parcel or the error for each, in order.

    One carrier being unreachable does not hide the others, so the caller gets a
    result per number instead of a single failure.
    """
    for number in numbers:
        try:
            yield track(number, fetch=fetch)
        except TrackingError as exc:
            yield exc
