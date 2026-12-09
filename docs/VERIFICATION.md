# Verification · 9 December 2026

## Runtime

Windows, Python 3.12.0, Flask 3.1.3, Werkzeug 3.1.9, Waitress 3.0.2.
Browser checks use Playwright 1.62.1 with the installed Google Chrome in headless
mode. The browser has a fresh profile and an isolated temporary SQLite database.

## Automated calculation and integration suite

`python -m unittest discover -s tests -v`

**14 tests passed**, including 120 generated cases compared with the supplied
original calculation. Coverage includes inclusive dates, leap days, clipped and
multiple stays, duplicate names, unoccupied dates, no overlap, exact-cent rounding,
invalid values, CRUD, persistence across app instances, frozen payment snapshots,
payment reversal, transactional rollback, CSRF and opt-in demo data.

The original file and the supplied attachment have identical SHA-256 hashes.
The application never executes the original interactive `main()`.

## Browser acceptance checks

`npm run test:browser`

Verified through real browser actions:

- Desktop dashboard and RTL markup at 1440 × 1100.
- Add and edit a roommate; add/remove a residence interval in the form.
- Filter bills by type, search for a missing bill, and create a new bill.
- Record and undo a payment in the breakdown.
- Filter history by bill type and date, then reset the filters.
- All five screens at 390 × 844, with no document-level horizontal overflow.
- Open the mobile roommate dialog and close it with Escape.
- No JavaScript page errors in either browser context.

Screenshots in `docs/screenshots/` were rendered from the real Flask application
with fictional demo records. Desktop and mobile dashboard and breakdown images
were visually inspected, along with the mobile roommate modal.

## Operational scope

SQLite records survive server restarts. Demo and normal launcher modes use separate
database files. The local HTTP endpoint was verified to return 200.

This version supports one apartment without authentication. Public multi-tenant
hosting, user accounts and real payment processing are outside the implemented
scope. The README provides a Waitress command and notes the authentication and
HTTPS boundary for remote use. No public deployment or GitHub publication was made.
