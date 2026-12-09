# Product and design plan

## Purpose

A calm, Hebrew-first workspace for a single shared apartment. The main task is to
understand who owes what, see why, and record when the payment is complete.

## Visual language

- Deep forest green (`#174e40`) for identity and primary actions.
- Neutral green-tinted surfaces (`#f6f8f7`), white cards and fine borders.
- Restrained sage, lavender, peach and blue distinguish residents consistently.
- Warm yellow for electricity and cool blue for water. Statuses also include text.
- Heebo typography with a local Arial fallback, generous whitespace and a clear hierarchy.
- Custom inline SVG icons and a small architectural house illustration; no stock imagery.
- Subtle transitions, with `prefers-reduced-motion` support.

## Information architecture

| Screen | Main decision | Primary action |
| --- | --- | --- |
| Dashboard | What's open in the selected month? | Add a bill |
| Roommates | Who lived here, and when? | Add/edit a person and their stays |
| Bills | Which bill needs attention? | Add/edit a bill, inspect a split |
| Payment breakdown | How much does each person owe, and why? | Mark/undo payment |
| History | What happened during a period? | Filter by overlap, type and status |

Dashboard periods group bills by their finishing month; the label makes the
selected period explicit. History's date filter uses interval overlap, so a bill
spanning the requested dates stays discoverable. Payments are part of each bill's
breakdown, including their recorded date, rather than an unrelated second ledger.

## Interaction and accessibility

Shared, native `<dialog>` forms provide focus containment and Escape support.
Dangerous record deletion has a confirmation dialog. Validation errors stay next
to the form, and successful operations announce through an `aria-live` toast.
All data supplied by users is escaped before insertion in the DOM. Forms have
labels, controls have visible keyboard focus, tables have header cells, charts
have textual accessible descriptions, and navigation uses `aria-current`.

The desktop sidebar becomes a compact rail on tablets, then a bottom navigation
bar on phones. Cards stack, forms retain usable spacing, and large tables scroll
inside their own container. Donut charts and allocation progress bars provide a
visual companion to the exact numbers. The dashboard expense chart is hidden on
small screens to keep the primary tasks prominent.

## Application architecture

`Flask application factory → JSON routes → SQLite / pure calculation engine`

The frontend is plain HTML/CSS/JavaScript, with no bundler or frontend framework.
There is no global mutable Python bill object. Requests use parameterized SQL,
transactions, foreign keys, server validation, session-bound CSRF tokens and
response security headers. SQLite connections are scoped to requests.

Demo data is explicit and fictional. `run.py --demo` uses a separate database;
normal startup begins empty. Demo insertion refuses to overwrite a nonempty real
database. No user account system or external payment gateway is included.
