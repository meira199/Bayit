import tempfile
import unittest
from pathlib import Path
from bayit import create_app


class AppTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.database=str(Path(self.temp.name)/"test.sqlite3")
        self.app=create_app({"TESTING":True,"DATABASE":self.database,"SECRET_KEY":"tests"})
        self.client=self.app.test_client()
        self.client.get("/")
        with self.client.session_transaction() as session:
            self.headers={"X-CSRF-Token":session["csrf_token"]}

    def tearDown(self):
        self.temp.cleanup()

    def request(self,method,path,data=None):
        return self.client.open('/api'+path,method=method,json=data,headers=self.headers)

    def state(self):
        return self.client.get('/api/state').json

    def add_person(self,name="Noa",start="2026-01-01",finish=None):
        response=self.request('POST','/roommates',{"name":name,"color":"sage","stays":[{"start":start,"finish":finish}]})
        self.assertEqual(response.status_code,201,response.json)
        return response.json['id']

    def add_bill(self,amount="600.00"):
        response=self.request('POST','/bills',{"type":"electricity","amount":amount,"start":"2026-01-01","finish":"2026-01-30"})
        self.assertEqual(response.status_code,201,response.json)
        return response.json['id']

    def test_full_crud_payment_and_persistence(self):
        noa=self.add_person()
        self.add_person("Itay","2026-01-11")
        bid=self.add_bill()
        bill=self.state()['bills'][0]
        self.assertEqual([a['amount_cents'] for a in bill['allocations']],[36000,24000])
        aid=bill['allocations'][0]['id']
        self.assertEqual(self.request('PATCH',f'/allocations/{aid}',{"paid":True}).status_code,200)
        self.assertEqual(self.state()['bills'][0]['paid_cents'],36000)
        # A new process/factory reads exactly the same persistent data.
        second=create_app({"TESTING":True,"DATABASE":self.database})
        self.assertEqual(second.test_client().get('/api/state').json['bills'][0]['status'],'partial')
        self.assertEqual(self.request('DELETE',f'/bills/{bid}').status_code,400)
        self.assertEqual(self.request('PATCH',f'/allocations/{aid}',{"paid":False}).status_code,200)
        self.assertEqual(self.request('PUT',f'/bills/{bid}',{"type":"water","amount":"100.01","start":"2026-01-01","finish":"2026-01-30"}).status_code,200)
        self.assertEqual(sum(a['amount_cents'] for a in self.state()['bills'][0]['allocations']),10001)
        self.assertEqual(self.request('DELETE',f'/bills/{bid}').status_code,200)
        self.assertEqual(self.request('DELETE',f'/roommates/{noa}').status_code,200)
        self.assertEqual(len(self.state()['roommates']),1)

    def test_paid_snapshot_survives_roommate_change_and_delete(self):
        rid=self.add_person()
        self.add_person("Itay")
        self.add_bill()
        bill=self.state()['bills'][0]
        aid=bill['allocations'][0]['id']
        self.request('PATCH',f'/allocations/{aid}',{"paid":True})
        self.request('PUT',f'/roommates/{rid}',{"name":"Renamed","color":"blue","stays":[{"start":"2026-01-20","finish":None}]})
        self.assertEqual(self.state()['bills'][0]['allocations'][0]['name'],'Noa')
        self.request('DELETE',f'/roommates/{rid}')
        a=self.state()['bills'][0]['allocations'][0]
        self.assertIsNone(a['roommate_id'])
        self.assertEqual(a['amount_cents'],30000)
        self.request('PATCH',f'/allocations/{aid}',{"paid":False})
        self.assertEqual(len(self.state()['bills'][0]['allocations']),1)
        self.assertEqual(self.state()['bills'][0]['allocations'][0]['amount_cents'],60000)

    def test_roommate_mutation_recalculates_open_bills(self):
        rid=self.add_person()
        self.add_bill()
        self.add_person("Itay")
        self.assertEqual(len(self.state()['bills'][0]['allocations']),2)
        self.request('DELETE',f'/roommates/{rid}')
        self.assertEqual(self.state()['bills'][0]['allocations'][0]['amount_cents'],60000)
        self.request('DELETE',f'/roommates/{self.state()["roommates"][0]["id"]}')
        self.assertEqual(self.state()['bills'][0]['status'],'unallocated')
        self.add_person("New")
        self.assertEqual(self.state()['bills'][0]['status'],'unpaid')

    def test_rejected_bill_rolls_back_and_validation_is_structured(self):
        response=self.request('POST','/bills',{"type":"water","amount":"50","start":"2026-01-01","finish":"2026-01-30"})
        self.assertEqual(response.status_code,400)
        self.assertEqual(self.state()['bills'],[])
        self.add_person()
        for amount in ['NaN','Infinity','-1','0','1.001','10000001',None,{},True]:
            r=self.request('POST','/bills',{"type":"water","amount":amount,"start":"2026-01-01","finish":"2026-01-30"})
            self.assertEqual(r.status_code,400,(amount,r.json))
        self.assertEqual(self.request('POST','/roommates',{"name":" ","stays":[]}).status_code,400)
        self.assertEqual(self.request('POST','/roommates',{"name":"A","stays":[{"start":"2026-01-01","finish":"2026-01-20"},{"start":"2026-01-20","finish":None}]}).status_code,400)
        self.assertEqual(self.request('POST','/roommates',{"name":"A","stays":[{"start":"bad","finish":None}]}).status_code,400)
        for kind in [None,{},[],42]:
            self.assertEqual(self.request('POST','/bills',{"type":kind,"amount":"10","start":"2026-01-01","finish":"2026-01-30"}).status_code,400)
        self.assertEqual(self.request('POST','/roommates',{"name":"A","stays":[{"start":"2026-01-01","finish":False}]}).status_code,400)
        self.assertEqual(self.request('PATCH','/allocations/99',{"paid":"yes"}).status_code,400)
        self.assertEqual(self.request('DELETE','/roommates/999').status_code,404)

    def test_security_and_html_shell(self):
        response=self.client.get('/')
        self.assertIn('dir="rtl"',response.text)
        self.assertIn("frame-ancestors 'none'",response.headers['Content-Security-Policy'])
        self.assertEqual(self.client.post('/api/roommates',json={}).status_code,403)
        self.assertEqual(self.client.post('/api/roommates',data='invalid',headers=self.headers).status_code,400)
        self.assertEqual(self.client.get('/api/state').headers['Cache-Control'],'no-store')
        for path in ['/static/app.js','/static/styles.css','/static/favicon.svg']:
            with self.client.get(path) as asset:
                self.assertEqual(asset.status_code,200)

    def test_demo_is_opt_in_idempotent_and_does_not_replace_real_data(self):
        self.assertEqual(self.state()['roommates'],[])
        self.assertFalse(self.state()['demo'])
        self.assertEqual(self.request('POST','/demo',{}).status_code,200)
        first=self.state()
        self.assertEqual(len(first['roommates']),4)
        self.assertEqual(len(first['bills']),12)
        for bill in first['bills']:
            self.assertEqual(sum(a['amount_cents'] for a in bill['allocations']),bill['amount_cents'])
        self.request('POST','/demo',{})
        self.assertEqual(len(self.state()['bills']),12)

    def test_demo_rejects_nonempty_real_database(self):
        self.add_person()
        self.assertEqual(self.request('POST','/demo',{}).status_code,400)
        self.assertFalse(self.state()['demo'])

    def test_public_demo_shows_examples_and_rejects_writes_with_valid_token(self):
        demo_app = create_app({
            "DATABASE": str(Path(self.temp.name) / "portfolio.sqlite3"),
            "DEMO": True,
            "PUBLIC_DEMO": True,
            "SESSION_COOKIE_SECURE": True,
        })
        client = demo_app.test_client()
        origin = "https://localhost"
        page = client.get("/", base_url=origin)
        self.assertIn("data-public-demo", page.text)
        self.assertIn("; Secure", page.headers["Set-Cookie"])
        with client.session_transaction(base_url=origin) as session:
            headers = {"X-CSRF-Token": session["csrf_token"]}
        state = client.get("/api/state", base_url=origin).json
        self.assertEqual(len(state["bills"]), 12)
        response = client.post("/api/roommates", base_url=origin, headers=headers, json={
            "name": "Write check", "stays": [{"start": "2026-01-01", "finish": None}],
        })
        self.assertEqual(response.status_code, 403)
        self.assertIn("לצפייה בלבד", response.json["error"])
        self.assertEqual(client.get("/api/state", base_url=origin).json, state)


if __name__=='__main__':
    unittest.main()
