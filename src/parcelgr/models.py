"""What a carrier's answer looks like once it is parsed."""

from dataclasses import dataclass, field
from typing import Optional, Tuple


@dataclass(frozen=True)
class Event:
    """One line of a parcel's history, in the carrier's own words.

    The wording is never translated or mapped onto a common vocabulary. Carriers
    disagree about what their states mean, and a parcel's fate often turns on the
    exact phrase, so the caller sees what the carrier actually said.
    """

    at: str
    """The carrier's own timestamp, as it printed it. Formats differ per carrier."""

    status: str
    """The carrier's own description of what happened."""

    place: str = ""
    """Where it happened, when the carrier says. Often a depot or branch name."""


@dataclass(frozen=True)
class Parcel:
    number: str
    carrier: str
    events: Tuple[Event, ...] = field(default_factory=tuple)

    delivered: Optional[bool] = None
    """True, False, or None when the carrier does not say outright."""

    note: str = ""
    """A free-text remark the carrier attached to the parcel, if any."""

    destination: str = ""
    """The branch or depot holding the parcel, when the carrier names one."""

    destination_phone: str = ""
    """That branch's telephone number, when the carrier gives one."""

    @property
    def last(self) -> Optional[Event]:
        """The most recent event, or None for a parcel with no history yet."""
        return self.events[-1] if self.events else None
