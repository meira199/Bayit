# Preserving the original calculation

The supplied Python program is preserved byte for byte in `original/roommates_original.py`.
SHA-256: `F6B97E9DE11B19E04390F61E8EEE4BF858D081767FF7F21BE00E9773C5C09A3B`.
It remains a historical reference and is never imported by the web application, because
it executes `main()` and prompts for console input at import time.

## Original method → web adaptation

The original `Bill.calcalite` performs these stages. `bayit/calculator.py` retains them:

1. Exclude residents whose stays do not overlap the bill.
2. Clip each stay to the start and finish of the bill.
3. Visit every day, **including both endpoints**, and build an occupancy histogram.
4. Calculate `alpha = sum(occupant_count * number_of_days)`.
5. Calculate the rate `tr = bill_amount / alpha`.
6. Multiply each person's included days by that rate.

For example, with a ₪600 bill, 30 days for Noa and 20 for Itay:
`alpha = 50`, `tr = ₪12/person-day`; the shares are ₪360 and ₪240.
The engine retains the original daily histogram explicitly, rather than silently
substituting a different splitting policy.

**This is person-day weighting.** A resident's contribution has a constant rate across
the bill period. It does not divide each calendar day's cost equally among the
people present that day. Unoccupied days contribute zero to `alpha`; the entire bill
is still allocated among the residents who overlap it. These are original semantics.

## Intentional bug fixes and extensions

- Stable integer identities replace name matching. Different people may share a name.
- Multiple non-overlapping stays per person are supported. Each person is counted
  at most once on each day. API validation rejects overlapping stays.
- Open-ended stays are clipped to the bill's finish; no arbitrary departure date is required.
- No overlap produces a useful validation error and rolls back creation, instead of
  division by zero, sentinel strings, or console output.
- Positive finite amounts with at most two decimal places are required.
- Money is stored as **integer agorot**, with no floating point money in storage.
- The mathematically equivalent original allocation is computed using integer
  `divmod(amount_cents * resident_days, alpha)`. Remaining cents go to the largest
  fractional remainders; ties use ascending resident ID. This corrects the original
  independent whole-shekel rounding, which could change the sum of shares.
- Bill periods are limited to 3,661 included days to bound work in a web request.
- No console `input()`, debug prints, mutation of input dates, recursive menus,
  `pickle` loading, or formatting side effects run in the server.
- Bills are calculated individually and aggregated by their persisted type in the UI.
  This avoids the original `add_type` index assumptions and destructive `__str__`.

## Historical consistency

Each bill stores its own allocation rows with name, color, day count, amount and
payment timestamp. The first recorded payment freezes the entire bill's allocation.
Roommate changes recalculate bills without recorded payments. Frozen bills retain
their original names and shares, even when a roommate is deleted.

Editing or deleting a bill requires undoing all its payment marks first. Undoing the
last payment recalculates with the current residents. If a roommate change leaves
an open bill without any overlapping residents, the bill remains visible with
`unallocated` status and no allocations. Adding coverage recalculates it again.

The payment marks record that a payment was made elsewhere; this app does not
move money or connect to a payment provider.

## Verification

`test_original_algorithm_parity_on_120_generated_cases` loads only definitions from
the preserved program using Python's AST (without executing `main()`). It runs the
original `Bill.calcalite` and the web engine on identical generated inputs, asserting
identical day counts and a difference of less than one agora per share. That bounded
difference is the documented exact-cent correction. The cases include varying
occupancy, partial overlap, excluded residents, and leap-year dates.

Other tests cover inclusive days, multiple stays, duplicate names, vacant periods,
one-day bills, maximum dates, conservation of cents, invalid input, persistence,
CRUD, CSRF, rollback, and payment snapshots.
