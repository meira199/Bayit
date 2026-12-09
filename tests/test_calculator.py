import ast
import contextlib
import io
import random
import unittest
from datetime import date, timedelta
from pathlib import Path

from bayit.calculator import NoOccupants, calculate_bill


def resident(rid, start, finish=None, name=None):
    return {"id": rid, "name": name or f"Person {rid}", "color": "sage",
            "stays": [{"start": start, "finish": finish}]}


class CalculatorTests(unittest.TestCase):
    def test_inclusive_clipped_stays_and_partial_month(self):
        result = calculate_bill(60000, date(2026, 1, 1), date(2026, 1, 30), [
            resident(1, "2025-12-01", "2026-02-01"), resident(2, "2026-01-11", "2026-01-30"),
            resident(3, "2026-03-01")])
        self.assertEqual(result["person_days"], 50)
        self.assertEqual([(a["days"], a["amount_cents"]) for a in result["allocations"]], [(30, 36000), (20, 24000)])
        self.assertEqual(result["histogram"], {1: 10, 2: 20})

    def test_rounding_conserves_every_cent_with_stable_ties(self):
        result = calculate_bill(100, date(2026, 1, 1), date(2026, 1, 1), [resident(i, "2026-01-01") for i in [3, 1, 2]])
        self.assertEqual({a["roommate_id"]: a["amount_cents"] for a in result["allocations"]}, {1: 34, 2: 33, 3: 33})

    def test_vacant_days_do_not_change_original_weighting(self):
        result = calculate_bill(10000, date(2026, 1, 1), date(2026, 1, 10), [resident(1, "2026-01-05", "2026-01-05")])
        self.assertEqual(result["vacant_days"], 9)
        self.assertEqual(result["allocations"][0]["amount_cents"], 10000)

    def test_multiple_stays_and_equal_names_use_identity(self):
        a=resident(1, "2026-01-01", "2026-01-02", "Same name")
        a["stays"].append({"start":"2026-01-05", "finish":"2026-01-05"})
        b=resident(2, "2026-01-01", "2026-01-01", "Same name")
        result=calculate_bill(10000, date(2026,1,1), date(2026,1,5), [a,b])
        self.assertEqual([r["amount_cents"] for r in result["allocations"]], [7500,2500])

    def test_leap_day_and_maximum_date(self):
        result=calculate_bill(100, date(2024,2,28), date(2024,3,1), [resident(1,"2024-02-28")])
        self.assertEqual(result["person_days"],3)
        self.assertEqual(calculate_bill(100,date.max,date.max,[resident(1,"9999-12-31")])["person_days"],1)

    def test_no_overlap_and_invalid_input(self):
        with self.assertRaises(NoOccupants):
            calculate_bill(100,date(2026,1,1),date(2026,1,2),[resident(1,"2026-02-01")])
        for amount in [0,-1,1.5,True]:
            with self.assertRaises(ValueError):
                calculate_bill(amount,date(2026,1,1),date(2026,1,2),[])
        with self.assertRaises(ValueError):
            calculate_bill(1,date(2026,1,2),date(2026,1,1),[])

    def test_original_algorithm_parity_on_120_generated_cases(self):
        # Load definitions through AST; the untouched original's main() must not run.
        original=Path(__file__).resolve().parents[1]/"original"/"roommates_original.py"
        tree=ast.parse(original.read_text(encoding="utf-8-sig"))
        tree.body=[n for n in tree.body if isinstance(n,(ast.Import,ast.ImportFrom,ast.ClassDef,ast.FunctionDef))]
        namespace={}
        exec(compile(tree,str(original),"exec"),namespace)
        rng=random.Random(42)
        anchor=date(2024,2,1)
        for trial in range(120):
            people=[]
            for rid in range(1,rng.randint(2,8)):
                start=anchor+timedelta(days=rng.randint(-15,28))
                finish=start+timedelta(days=rng.randint(0,55))
                people.append(resident(rid,start.isoformat(),finish.isoformat()))
            people.append(resident(99,"2024-02-01","2024-03-01"))
            amount=rng.randint(1,1000000)
            original_bill=namespace["Bill"].__new__(namespace["Bill"])
            original_bill.listP=[{"name":p["name"],"start":date.fromisoformat(p["stays"][0]["start"]),"finish":date.fromisoformat(p["stays"][0]["finish"])} for p in people]
            bill={"name":"e","start":anchor,"finish":date(2024,3,1),"amount":amount/100}
            with contextlib.redirect_stdout(io.StringIO()):
                old=original_bill.calcalite(bill)
            result=calculate_bill(amount,anchor,date(2024,3,1),people)
            by_name={a["name"]:a for a in result["allocations"]}
            self.assertEqual(sum(a["amount_cents"] for a in result["allocations"]),amount)
            for old_person in old[1:]:
                new_person=by_name[old_person["name"]]
                self.assertEqual(old_person["day amount"],new_person["days"])
                self.assertLess(abs(old_person["needs to pay"]-new_person["amount_cents"]/100),.010000001)


if __name__ == "__main__":
    unittest.main()
