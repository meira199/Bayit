# בַּיִת · Bayit

**A considered workspace for shared living.** A Hebrew, right-to-left web app for
roommates, electricity and water bills, and fair payment splits by actual days of residence.

Built with **Python · Flask · SQLite · HTML · CSS · JavaScript**.
No frontend build step is required.

![Bayit dashboard](docs/screenshots/dashboard-desktop.png)

[Mobile dashboard](docs/screenshots/dashboard-mobile.png) ·
[Payment breakdown](docs/screenshots/breakdown-desktop.png) ·
[Mobile form](docs/screenshots/roommate-modal-mobile.png)

## Quick start

Requires Python 3.10 or newer. From this directory:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python run.py --demo
```

Open **http://127.0.0.1:5050**. If Windows maps `python` to the Microsoft Store,
use `py -3` in the first command or the full path to an installed Python executable.

`--demo` uses **`instance/demo.sqlite3`** with four fictional roommates and six months
of bills. Run without `--demo` for an empty apartment, stored independently in
**`instance/bayit.sqlite3`**:

```powershell
.venv\Scripts\python run.py
```

Use `--port 5051` to run a second instance. The database persists across restarts;
copy its file while the server is stopped to make a backup. Databases and virtual
environments are ignored by Git. There are no secrets or real resident records
in the demo seed.

## What you can do

- **Dashboard:** choose a month; see bills, pending and recorded payments, six-month
  expenses, and each roommate's outstanding share.
- **Roommates:** add, edit and delete people; manage multiple non-overlapping stays,
  including open-ended residence periods and personal colors.
- **Bills:** add, edit and delete water/electricity bills, search, and filter by type.
- **Payment breakdown:** inspect person-days, exact shares, a visual split and payment
  timestamps; mark and undo payments.
- **History:** filter by overlapping date range, bill type and payment status.
- Responsive layouts, keyboard-accessible dialogs, form validation, confirmations,
  reduced-motion support and designed empty/error/success states.

## The original algorithm is preserved

The supplied program is untouched in [`original/roommates_original.py`](original/roommates_original.py).
The engine in [`bayit/calculator.py`](bayit/calculator.py) keeps the same clipping,
inclusive day counting, daily occupancy histogram and person-day weighting.
It fixes unsafe input handling, identity collisions and rounding discrepancies.

```text
share = bill amount × resident's included days / all residents' included days
```

All monetary records use integer agorot. Largest-remainder rounding guarantees
the shares sum to the exact bill total. See [the algorithm notes](docs/ALGORITHM.md)
for the original-to-web mapping, edge cases and historical payment rules.

## Tests

```powershell
.venv\Scripts\python -m unittest discover -s tests -v
node --check bayit/static/app.js
```

The standard-library test suite needs no separate test dependency. It includes
120 generated comparisons against the original `Bill.calcalite`, exact-cent
conservation, input edge cases, API CRUD, SQLite persistence, request protection,
transaction rollback and payment snapshot consistency.

Optional isolated browser checks (Node.js 18+ and Google Chrome on Windows):

```powershell
npm install
npm run test:browser
```

The browser suite starts its own Flask server with a temporary database and a
fresh browser profile. It checks real form submissions, editing, payment toggles,
search, history filters and all five mobile layouts, and regenerates screenshots.
It never attaches to an existing browser or modifies your apartment database.
On other platforms run `npx playwright install chromium` first. `PYTHON_BIN`,
`CHROME_PATH`, and `BAYIT_TEST_PORT` can override the defaults.

## Project structure

```text
bayit/
├── run.py                     # Local launcher and isolated demo mode
├── requirements.txt
├── bayit/
│   ├── __init__.py             # Flask factory, CSRF, headers, HTML shell
│   ├── calculator.py           # Original calculation method adapted for the web
│   ├── db.py                   # SQLite schema and connection lifecycle
│   ├── routes.py               # JSON API, validation, snapshots, demo seed
│   ├── templates/index.html
│   └── static/                # Responsive CSS, JS and SVG favicon
├── original/                  # Exact, untouched user-supplied code
├── docs/                      # Algorithm, design and verification notes
└── tests/                     # Calculation and functional integration tests
```

## Deploy the account version

The Render entry point is `hosted.py`. It uses Supabase Auth and persistent
PostgreSQL with account-scoped transactions, RLS, and a restricted database role.
The [Hebrew deployment guide](docs/DEPLOY-HE.md) covers upgrading the existing
Render service, Supabase settings, email confirmation and reset, database
migrations, environment variables, and importing an optional SQLite backup.

`run.py` and `portfolio.py` are local SQLite entry points for the original
single-apartment workflow and the read-only demo. The hosted entry point requires
Supabase configuration and uses PostgreSQL for every account operation.

## Running beyond the development server

For a persistent single-apartment deployment, set a strong stable `SECRET_KEY`
environment variable, then use the included Waitress dependency from this directory:

```powershell
.venv\Scripts\waitress-serve --listen=127.0.0.1:5050 --call bayit:create_app
```

That command runs the local, single-apartment app. For HTTPS with individual
accounts, use the configured `hosted:app` entry point described above. The app
records payments made elsewhere.

To run the PostgreSQL integration tests with an installed PostgreSQL 15+ binary
directory, set `BAYIT_TEST_PG_BIN` to that directory and rerun the unit-test command.
The test suite creates, restarts, and removes its own local cluster. Authentication
responses in the tests are simulated, while RLS, the migrations, and import are
tested against PostgreSQL.

Google Fonts supplies Heebo when available; a system font fallback keeps the app
usable offline. All icons, charts, scripts and other styling are served locally.

Read the [design and architecture plan](docs/DESIGN.md). Flask's
[factory pattern](https://flask.palletsprojects.com/en/stable/patterns/appfactories/)
and [testing documentation](https://flask.palletsprojects.com/en/stable/testing/)
inform the application structure and test approach.
