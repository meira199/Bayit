"""Web adaptation of the user's Bill.calcalite; see docs/ALGORITHM.md.

The occupancy histogram and inclusive person-day weighting are preserved.
Only input handling, stable identities and exact-cent rounding are changed.
This module has no Flask, database, input(), or persistence dependencies.
"""
from collections import Counter
from datetime import date, timedelta


class NoOccupants(ValueError):
    pass


def calculate_bill(amount_cents, start, finish, roommates):
    if type(amount_cents) is not int or amount_cents <= 0:
        raise ValueError("Bill amount must be positive integer cents")
    if finish < start or (finish - start).days > 3660:
        raise ValueError("Invalid bill period")

    # Original stage 1: exclude non-overlapping stays, then clip to the bill.
    clipped = []
    for roommate in roommates:
        spans = []
        for stay in roommate["stays"]:
            a = max(start, date.fromisoformat(stay["start"]))
            b = min(finish, date.fromisoformat(stay["finish"]) if stay["finish"] else finish)
            if a <= b:
                spans.append((a, b))
        if spans:
            clipped.append((roommate, spans))

    # Original stage 2: histogram {occupants on a day: number of such days}.
    histogram = Counter()
    resident_days = Counter()
    current = start
    for _ in range((finish - start).days + 1):
        occupants = 0
        for roommate, spans in clipped:
            if any(a <= current <= b for a, b in spans):
                occupants += 1
                resident_days[roommate["id"]] += 1
        histogram[occupants] += 1
        # Avoid overflowing date.max after the final included day.
        if current < finish:
            current += timedelta(days=1)

    # Original alpha and tr: amount / sum(occupants * day_count).
    alpha = sum(occupants * days for occupants, days in histogram.items())
    if not alpha:
        raise NoOccupants("אין שותפים שגרו בדירה בתקופת החשבון. יש להוסיף תקופת מגורים מתאימה.")

    allocations = []
    for roommate, _ in clipped:
        days = resident_days[roommate["id"]]
        cents, remainder = divmod(amount_cents * days, alpha)
        allocations.append({"roommate_id": roommate["id"], "name": roommate["name"],
                            "color": roommate["color"], "days": days,
                            "amount_cents": cents, "remainder": remainder})
    # Largest remainder: exact integer arithmetic; deterministic ties by identity.
    leftover = amount_cents - sum(a["amount_cents"] for a in allocations)
    order = sorted(allocations, key=lambda a: (-a["remainder"], a["roommate_id"]))
    for allocation in order[:leftover]:
        allocation["amount_cents"] += 1
    for allocation in allocations:
        del allocation["remainder"]
    return {"allocations": allocations, "person_days": alpha,
            "period_days": (finish - start).days + 1,
            "vacant_days": histogram.get(0, 0), "histogram": dict(sorted(histogram.items())),
            "rate_cents": amount_cents / alpha}
