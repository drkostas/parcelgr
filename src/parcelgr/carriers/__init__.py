"""One reader per carrier.

A reader is a module with four names:

    NAME            the carrier's short name, as it appears on a Parcel
    matches(number) True when this carrier's numbers look like that
    parse(body, n)  turn a fetched response into a Parcel, no network
    track(n, fetch) fetch and parse, using the fetcher it is given

Keeping parse() separate from track() is what makes the readers testable: the
tests call parse() on a saved response and never touch the network.

To add a carrier, write that module and add it to READERS below.
"""

from . import acs, speedex, taxydema

READERS = (speedex, taxydema, acs)

__all__ = ["READERS", "speedex", "taxydema", "acs"]
