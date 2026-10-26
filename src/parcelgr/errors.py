"""The two things that go wrong when you ask a carrier about a parcel."""


class TrackingError(Exception):
    """The carrier could not be read: a network failure, or an unexpected answer."""


class UnknownCarrier(TrackingError):
    """No reader recognised the shape of this tracking number."""


class ParcelNotFound(TrackingError):
    """The carrier answered, and says it has no parcel with that number."""
