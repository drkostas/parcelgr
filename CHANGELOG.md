# Changelog

## Unreleased

- `track()` raises `TrackingError` when a carrier answers with an HTTP error status its reader
  does not interpret, such as a 500 while the carrier's site is down. Before, urllib's own
  `HTTPError` escaped, which broke the documented promise of `track()` and stopped `track_all()`
  at that number instead of reporting it and carrying on. A status a reader does interpret
  keeps its meaning (Taxydema's 404 is still `ParcelNotFound`).

## 0.1.0

First release. Readers for Speedex, Taxydema and ACS behind one `track()` call that tells the
carrier from the shape of the tracking number, a `track_all()` that keeps going past a carrier
it cannot reach, and a command line. DHL Express is a known gap, described in the README.
