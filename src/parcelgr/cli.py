"""Command line: parcelgr <tracking number> [<tracking number>...]"""

import argparse
import json
import sys
from typing import List, Optional

from . import __version__, carriers, track_all
from .errors import TrackingError
from .models import Parcel


def _as_dict(parcel: Parcel) -> dict:
    return {
        "number": parcel.number,
        "carrier": parcel.carrier,
        "delivered": parcel.delivered,
        "note": parcel.note,
        "destination": parcel.destination,
        "destination_phone": parcel.destination_phone,
        "events": [{"at": e.at, "status": e.status, "place": e.place} for e in parcel.events],
    }


def _print_parcel(parcel: Parcel, last: int) -> None:
    head = f"{parcel.number}  [{parcel.carrier}]"
    if parcel.delivered:
        head += "  DELIVERED"
    print(head)
    events = parcel.events[-last:] if last > 0 else parcel.events
    for event in events:
        place = f" ({event.place})" if event.place else ""
        print(f"    {event.at:<22} {event.status}{place}")
    if parcel.note:
        print(f"    note: {parcel.note}")
    if parcel.destination:
        phone = f", tel {parcel.destination_phone}" if parcel.destination_phone else ""
        print(f"    held at: {parcel.destination}{phone}")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="parcelgr",
        description="Ask a courier where a parcel is. The courier is told from the "
                    "shape of the tracking number.",
        epilog="Carriers in this version: " + ", ".join(carriers()),
    )
    parser.add_argument("numbers", nargs="*", metavar="NUMBER", help="one or more tracking numbers")
    parser.add_argument("--last", type=int, default=4, metavar="N",
                        help="show the last N events per parcel, 0 for all (default 4)")
    parser.add_argument("--json", action="store_true", help="print JSON instead of text")
    parser.add_argument("--carriers", action="store_true", help="list the carriers and exit")
    parser.add_argument("--version", action="version", version=f"parcelgr {__version__}")
    args = parser.parse_args(argv)

    if args.carriers:
        for name in carriers():
            print(name)
        return 0

    if not args.numbers:
        parser.print_help()
        return 2

    results = list(track_all(args.numbers))

    if args.json:
        print(json.dumps(
            [_as_dict(r) if isinstance(r, Parcel) else {"error": str(r)} for r in results],
            ensure_ascii=False, indent=1))
        return 0 if all(isinstance(r, Parcel) for r in results) else 1

    failed = False
    for number, result in zip(args.numbers, results):
        if isinstance(result, TrackingError):
            print(f"{number}\n    {result}", file=sys.stderr)
            failed = True
        else:
            _print_parcel(result, args.last)
        print()
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
