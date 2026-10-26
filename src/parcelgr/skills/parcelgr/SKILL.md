---
name: parcelgr
description: Use when someone wants to know where a parcel is and has only a tracking number, when a confirmation email gives a number without naming the courier, or when several parcels have to be checked at once. Covers the Greek couriers Speedex, Taxydema and ACS, what each one's numbers look like, what their statuses mean in practice, and why DHL Express cannot be read this way.
---

# Tracking a parcel from the number alone

`parcelgr` takes a tracking number, works out which courier it belongs to from the number's
shape, and returns that parcel's history. It makes one HTTP request per carrier, two for ACS,
and needs no browser, no API key and no account.

```python
import parcelgr

parcel = parcelgr.track("1234567890")
print(parcel.carrier, parcel.last.at, parcel.last.status)
```

Or from a shell, which is usually enough:

```
parcelgr 1234567890 JJD014600099900011122 --last 6
```

## Which courier a number belongs to

| Shape | Courier |
|---|---|
| `JJD0146` then 15 to 22 digits | Speedex |
| `IHB` then 8 to 16 digits | Taxydema |
| exactly 10 digits | ACS |

`parcelgr.detect(number)` answers this without a request. It returns `None` rather than
guessing, so an unrecognised number never silently reaches the wrong courier.

## Reading the answer

Statuses come back in the courier's own words, untranslated. That is deliberate, because the
exact phrase is often what decides what the person should do. The ones worth recognising:

| Status | What it means in practice |
|---|---|
| `ΠΡΟΣ ΠΑΡΑΔΟΣΗ` | on a van now. Nothing to collect, and going to the branch risks missing the delivery. |
| `ΔΡΟΜΟΛΟΓΗΣΗ` | assigned to a route, normally minutes before the above. |
| `ΕΙΣΑΓΩΓΗ ΣΕ ΚΑΤΑΣΤΗΜΑ` | scanned into a branch. Collectable, and this is the event to watch for after a failed delivery. |
| `ΑΠΟΥΣΙΑ ΠΑΡΑΛΗΠΤΗ` | nobody answered. Usually followed by a branch scan the same evening. |
| `ΑΙΤΗΜΑ ΠΑΡΑΛΗΠΤΗ HOLD` | the recipient asked for it to be held, so no further delivery will be attempted and someone has to collect it. |
| `ΟΡΙΣΤΗΚΕ ΝΕΑ ΗΜΕΡΟΜΗΝΙΑ ΠΑΡΑΔΟΣΗΣ` | another attempt is scheduled. |
| `HOLD ΕΩΣ <date>` | a deadline. After that date the parcel goes back to the sender, so this is the one status to act on immediately. |

`parcel.destination` and `parcel.destination_phone` name the branch holding a parcel, when the
courier gives them. Telephoning that branch before travelling settles in seconds what no
tracking page states, such as whether a van has already returned.

## Things that are easy to get wrong

**A courier's own words beat a status code.** A parcel can read `ΑΠΟΥΣΙΑ ΠΑΡΑΛΗΠΤΗ` without a
routing event before it, which means a clerk closed an attempt on a parcel that never left the
branch. Read the ordered history, not just the newest line.

**Branch opening hours are usually not published.** Several couriers list a branch's address
and telephone and nothing else, and their map links point at a bare address with no business
listing. Directory sites commonly refuse automated requests. Telephoning is the answer.

**DHL Express cannot be read this way, and its numbers look exactly like ACS's.** Its
unauthenticated endpoint does not answer a plain HTTP client and its documented API returns 401
without a key. A DHL Express waybill is ten digits and so is an ACS tracking number, so `detect()`
answers `acs` for both and nothing can do better from the number alone. Tracking a DHL number
therefore asks ACS about it and raises `ParcelNotFound`, which is the honest answer rather than a
wrong one. When DHL hands a parcel to a
Greek courier for the last leg, that courier issues a new number, and the forwarding email
carries both. Track the new number here.

## Watchlists

The package keeps no state. `parcelgr.track_all(numbers)` takes any iterable of strings and
yields a `Parcel` or a `TrackingError` for each, in order, so one unreachable courier never
hides the rest. Store the numbers wherever suits the caller, for example a JSON file mapping
each number to a label.
