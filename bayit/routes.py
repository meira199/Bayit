import calendar
import re
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from flask import Blueprint, abort, jsonify, request
from .auth import account_api
from .calculator import NoOccupants, calculate_bill
from .db import get_db, roommates_data

api = Blueprint("api", __name__, url_prefix="/api")
COLORS = ["sage", "lavender", "peach", "blue", "rose", "sand"]


def body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValueError("יש לשלוח נתונים תקינים.")
    return data


def parse_date(value, label="תאריך"):
    try:
        if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError
        return date.fromisoformat(value)
    except (ValueError, TypeError):
        raise ValueError(f"{label} אינו תקין.") from None


def validate_period(start, finish, open_end=False):
    a = parse_date(start, "תאריך התחלה")
    b = None if open_end and (finish is None or finish == "") else parse_date(finish, "תאריך סיום")
    if b and b < a:
        raise ValueError("תאריך הסיום חייב להיות אחרי תאריך ההתחלה או באותו היום.")
    return a, b


def validate_roommate(data):
    name = data.get("name")
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 60:
        raise ValueError("יש להזין שם באורך של עד 60 תווים.")
    color = data.get("color", "sage")
    if color not in COLORS:
        raise ValueError("יש לבחור צבע מהרשימה.")
    stays = data.get("stays")
    if not isinstance(stays, list) or not 1 <= len(stays) <= 30:
        raise ValueError("יש להזין לפחות תקופת מגורים אחת (עד 30 תקופות).")
    periods = []
    for stay in stays:
        if not isinstance(stay, dict):
            raise ValueError("תקופת המגורים אינה תקינה.")
        periods.append(validate_period(stay.get("start"), stay.get("finish"), True))
    periods.sort(key=lambda p: p[0])
    for previous, current in zip(periods, periods[1:]):
        if previous[1] is None or current[0] <= previous[1]:
            raise ValueError("תקופות המגורים של אותו שותף אינן יכולות לחפוף.")
    return name.strip(), color, periods


def validate_bill(data):
    kind = data.get("type")
    if not isinstance(kind, str) or kind not in {"electricity", "water"}:
        raise ValueError("יש לבחור חשבון מים או חשמל.")
    try:
        amount = Decimal(str(data.get("amount", "")))
        if not amount.is_finite() or amount <= 0 or amount > 10000000 or amount.as_tuple().exponent < -2:
            raise InvalidOperation
        cents = int(amount * 100)
    except (InvalidOperation, ValueError, TypeError, OverflowError):
        raise ValueError("יש להזין סכום חיובי, עם עד שתי ספרות אחרי הנקודה (עד 10 מיליון ₪).") from None
    start, finish = validate_period(data.get("start"), data.get("finish"))
    if (finish - start).days > 3660:
        raise ValueError("תקופת חשבון יכולה להיות באורך של עד עשר שנים.")
    note = data.get("note", "")
    if not isinstance(note, str) or len(note) > 500:
        raise ValueError("הערה יכולה להכיל עד 500 תווים.")
    return kind, cents, start.isoformat(), finish.isoformat(), note.strip()


def require_row(table, row_id):
    # All callers supply a literal table name, never user-controlled SQL.
    row = get_db().execute(f"SELECT * FROM {table} WHERE id=?", (row_id,)).fetchone()
    if row is None:
        abort(404)
    return row


def is_locked(bill_id):
    return get_db().execute("SELECT 1 FROM allocations WHERE bill_id=? AND paid_at IS NOT NULL", (bill_id,)).fetchone() is not None


def calculate(row):
    return calculate_bill(row["amount_cents"], date.fromisoformat(str(row["start"])),
                          date.fromisoformat(str(row["finish"])), roommates_data())


def save_allocations(bill_id, result):
    db = get_db()
    db.execute("DELETE FROM allocations WHERE bill_id=?", (bill_id,))
    for a in result["allocations"]:
        db.execute("INSERT INTO allocations(bill_id,roommate_id,name,color,days,amount_cents) VALUES(?,?,?,?,?,?)",
                   (bill_id, a["roommate_id"], a["name"], a["color"], a["days"], a["amount_cents"]))


def refresh_open_bills():
    for row in get_db().execute("SELECT * FROM bills").fetchall():
        if not is_locked(row["id"]):
            try:
                result = calculate(row)
            except NoOccupants:
                result = {"allocations": []}
            save_allocations(row["id"], result)


@api.get("/state")
@account_api
def state():
    db = get_db()
    bills = []
    for row in db.execute("SELECT id, type, amount_cents, start, finish, note, created_at FROM bills ORDER BY finish DESC, id DESC"):
        bill = dict(row)
        bill["allocations"] = [dict(a) for a in db.execute(
            "SELECT id, bill_id, roommate_id, name, color, days, amount_cents, paid_at FROM allocations WHERE bill_id=? ORDER BY id",
            (row["id"],),
        )]
        bill["paid_cents"] = sum(a["amount_cents"] for a in bill["allocations"] if a["paid_at"])
        bill["person_days"] = sum(a["days"] for a in bill["allocations"])
        bill["locked"] = any(a["paid_at"] for a in bill["allocations"])
        bill["status"] = ("unallocated" if not bill["allocations"] else "paid" if all(a["paid_at"] for a in bill["allocations"])
                          else "partial" if bill["locked"] else "unpaid")
        bills.append(bill)
    return jsonify(roommates=roommates_data(), bills=bills,
                   demo=db.execute("SELECT 1 FROM meta WHERE key='demo'").fetchone() is not None,
                   today=date.today().isoformat())


@api.post("/roommates")
@api.put("/roommates/<int:roommate_id>")
@account_api
def save_roommate(roommate_id=None):
    name, color, periods = validate_roommate(body())
    db = get_db()
    with db:
        if roommate_id is None:
            roommate_id = db.execute("INSERT INTO roommates(name,color) VALUES(?,?) RETURNING id", (name, color)).fetchone()["id"]
        else:
            require_row("roommates", roommate_id)
            db.execute("UPDATE roommates SET name=?, color=? WHERE id=?", (name, color, roommate_id))
            db.execute("DELETE FROM stays WHERE roommate_id=?", (roommate_id,))
        for start, finish in periods:
            db.execute("INSERT INTO stays(roommate_id,start,finish) VALUES(?,?,?)",
                       (roommate_id, start.isoformat(), finish.isoformat() if finish else None))
        refresh_open_bills()
    return jsonify(id=roommate_id), 201 if request.method == "POST" else 200


@api.delete("/roommates/<int:roommate_id>")
@account_api
def delete_roommate(roommate_id):
    require_row("roommates", roommate_id)
    db = get_db()
    with db:
        db.execute("DELETE FROM roommates WHERE id=?", (roommate_id,))
        refresh_open_bills()
    return jsonify(ok=True)


@api.post("/bills")
@api.put("/bills/<int:bill_id>")
@account_api
def save_bill(bill_id=None):
    values = validate_bill(body())
    if bill_id is not None:
        require_row("bills", bill_id)
        if is_locked(bill_id):
            raise ValueError("כדי לערוך חשבון יש לבטל קודם את סימוני התשלום שלו בחלוקת התשלומים.")
    db = get_db()
    with db:
        if bill_id is None:
            bill_id = db.execute("INSERT INTO bills(type,amount_cents,start,finish,note) VALUES(?,?,?,?,?) RETURNING id", values).fetchone()["id"]
        else:
            db.execute("UPDATE bills SET type=?, amount_cents=?, start=?, finish=?, note=? WHERE id=?", (*values, bill_id))
        save_allocations(bill_id, calculate(require_row("bills", bill_id)))
    return jsonify(id=bill_id), 201 if request.method == "POST" else 200


@api.delete("/bills/<int:bill_id>")
@account_api
def delete_bill(bill_id):
    require_row("bills", bill_id)
    if is_locked(bill_id):
        raise ValueError("כדי למחוק חשבון יש לבטל קודם את סימוני התשלום שלו.")
    db = get_db()
    with db:
        db.execute("DELETE FROM bills WHERE id=?", (bill_id,))
    return jsonify(ok=True)


@api.patch("/allocations/<int:allocation_id>")
@account_api
def update_payment(allocation_id):
    data = body()
    if type(data.get("paid")) is not bool:
        raise ValueError("סטטוס התשלום אינו תקין.")
    row = require_row("allocations", allocation_id)
    db = get_db()
    with db:
        if data["paid"]:
            paid_at = row["paid_at"] or datetime.now(timezone.utc).isoformat()
        else:
            paid_at = None
        db.execute("UPDATE allocations SET paid_at=? WHERE id=?", (paid_at, allocation_id))
        # When the last payment is undone, bring the bill back to current stays.
        if not is_locked(row["bill_id"]):
            refresh_open_bills()
    return jsonify(ok=True)


@api.post("/demo")
@account_api
def demo():
    seed_demo()
    return jsonify(ok=True)


def seed_demo():
    db = get_db()
    if db.execute("SELECT 1 FROM meta WHERE key='demo'").fetchone():
        return
    if db.execute("SELECT 1 FROM roommates").fetchone() or db.execute("SELECT 1 FROM bills").fetchone():
        raise ValueError("נתוני הדוגמה זמינים רק בדירה ריקה.")
    today = date.today()
    # Demonstration periods relative to today; all details are fictional.
    year, month = today.year, today.month - 1
    if month == 0:
        year, month = year - 1, 12
    anchor = date(year, month, 1)
    with db:
        residents = []
        for i, name in enumerate(["נועה לוי", "איתי כהן", "מאיה רוזן", "דניאל ישראלי"]):
            rid = db.execute("INSERT INTO roommates(name,color) VALUES(?,?) RETURNING id", (name, COLORS[i])).fetchone()["id"]
            residents.append(rid)
            db.execute("INSERT INTO stays(roommate_id,start,finish) VALUES(?,?,NULL)",
                       (rid, anchor.replace(day=12 if i == 3 else 1).isoformat()))
        for offset in range(5, -1, -1):
            y, m = year, month - offset
            while m < 1:
                y, m = y - 1, m + 12
            start = date(y, m, 1)
            finish = date(y, m, calendar.monthrange(y, m)[1])
            if offset:
                # Residents lived here before the latest demo month too.
                db.execute("UPDATE stays SET start=? WHERE start>?", (start.isoformat(), start.isoformat()))
            for kind, amount in [("electricity", 86400 if offset == 0 else [74200, 91000, 82600, 78800, 93500][offset-1]),
                                 ("water", 24800 if offset == 0 else [22000, 26400, 23800, 25600, 23100][offset-1])]:
                bid = db.execute("INSERT INTO bills(type,amount_cents,start,finish,note) VALUES(?,?,?,?,?) RETURNING id",
                                 (kind, amount, start.isoformat(), finish.isoformat(), "נתוני דוגמה להמחשה")).fetchone()["id"]
                save_allocations(bid, calculate(require_row("bills", bid)))
                if offset:
                    db.execute("UPDATE allocations SET paid_at=? WHERE bill_id=?", (finish.isoformat()+"T12:00:00+00:00", bid))
        # Latest month includes a partial stay; refresh only the two open bills.
        db.execute("UPDATE stays SET start=? WHERE roommate_id=?", (anchor.replace(day=12).isoformat(), residents[-1]))
        refresh_open_bills()
        db.execute("UPDATE allocations SET paid_at=? WHERE bill_id=? AND roommate_id IN (?,?)",
                   (today.isoformat()+"T10:00:00+00:00", bid, *residents[:2]))
        db.execute("INSERT INTO meta(key,value) VALUES('demo','1')")
