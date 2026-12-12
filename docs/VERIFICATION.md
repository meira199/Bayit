# Verification · 9 December 2026

## Runtime

Windows, Python 3.12.0, Flask 3.1.3, Werkzeug 3.1.9, Waitress 3.0.2, PostgreSQL 17.12 and Psycopg 3.3.10.
Browser checks use Playwright 1.62.1 with the installed Google Chrome in headless
mode. The browser has a fresh profile and an isolated temporary SQLite database.

## Automated calculation and integration suite

`python -m unittest discover -s tests -v`

**22 tests passed** with `BAYIT_TEST_PG_BIN` configured, including 120 generated cases compared with the supplied
original calculation. Coverage includes inclusive dates, leap days, clipped and
multiple stays, duplicate names, unoccupied dates, no overlap, exact-cent rounding,
invalid values, CRUD, persistence across app instances, frozen payment snapshots,
payment reversal, transactional rollback, CSRF and opt-in demo data. The calculator
and original source were checked against the previous release byte for byte.

The account tests use simulated Supabase Auth responses to exercise registration,
confirmation, login, logout, token refresh and password reset. PostgreSQL tests
exercise real RLS as `bayit_runtime`, including blocked cross-account API requests,
forged ownership, forbidden cross-account references and queries without an account.
The persistence test keeps a paid allocation through logout, an additive migration,
a PostgreSQL restart and a new Flask app. The legacy import tests cover matching the
confirmed account, read-only preview, remapping IDs, historical amounts and payments,
idempotence, rollback and leaving the source file intact.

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
- Authentication pages rendered on desktop and at 390 × 844. Browser actions
  exercised registration, a simulated email code, the account page, logout and reset.

Screenshots in `docs/screenshots/` were rendered from the real Flask application
with fictional demo records. Desktop and mobile dashboard and breakdown images
were visually inspected, along with the mobile roommate modal.

## Operational scope

The hosted app uses Supabase PostgreSQL and Supabase Auth. The local SQLite
launchers are available for the original single-apartment workflow and demo.
This change was verified locally. The cloud project, live email delivery and the
existing Render service require the account owner's setup and acceptance checks
in [the deployment guide](DEPLOY-HE.md).
