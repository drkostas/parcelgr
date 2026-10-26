# parcelgr — notes for working in this repository

A public package. Everything here is read by strangers who found it today, so write for them.

## What it is

One reader per courier behind a single `track(number)` call that tells the courier from the
shape of the tracking number. Readers live in `src/parcelgr/carriers/`, one module each, with
four names: `NAME`, `matches(number)`, `parse(body, number)` and `track(number, fetch)`.

`parse` is separate from `track` on purpose. `parse` takes bytes and does no I/O, which is why
every test runs on a saved response with no network.

## Rules for this repository

- **No dependencies.** The standard library is enough, and it keeps the package safe to add to
  anything. Do not introduce `requests`, `httpx`, `beautifulsoup4` or similar.
- **Never translate a courier's wording.** Statuses, places and notes pass through as the
  courier wrote them. Callers act on the exact phrase, and mapping states onto a shared
  vocabulary loses the distinction that matters.
- **Never store a courier's token.** ACS publishes its header value on its own page and rotates
  it, so it is read fresh on each call.
- **Fixtures are invented.** Every tracking number, address, telephone number and place name in
  `tests/fixtures/` is made up. When you capture a new fixture from a real response, replace all
  of those before committing, and trim the capture to the part the reader actually parses.
- **One test per trap.** When a courier's format catches you out, add a test named after the
  mistake, not just a fix. `tests/test_speedex.py` has an example.

## Adding a courier

1. Write `src/parcelgr/carriers/<name>.py` with the four names above.
2. Add it to `READERS` in `src/parcelgr/carriers/__init__.py`.
3. Capture one response per interesting state, anonymise it, and put it in `tests/fixtures/`.
4. Write `tests/test_<name>.py` covering `matches`, the event order, a missing parcel, and
   anything the format does unusually.
5. Add a row to the README's carrier table and to the skill's shape table.

Check `matches()` against the other couriers' shapes too. Shapes do not overlap today, and a
new reader that claims someone else's numbers would silently send them to the wrong courier.

## Tests

```
pip install -e ".[test]"
pytest
```

`tests/test_offline.py` fails the suite if any test reaches the network. Keep it passing.
