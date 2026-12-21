import unittest,time
from fastapi.testclient import TestClient
from app import create_app
class BatchTests(unittest.TestCase):
    def test_batch_processing_and_conflict(self):
        with TestClient(create_app()) as c:
            p={"jobs":[{"text":'{"key":1}',"operation":"json_summary","idempotency_key":"a"},{"text":"name,age\nSam,22","operation":"csv_summary","idempotency_key":"b"}]}
            r=c.post("/batches",json=p);self.assertEqual(r.status_code,202,r.text)
            ids=r.json()["ids"]
            self.assertEqual(c.post("/batches",json=p).status_code,409)
            for _ in range(100):
                if all(c.get(f"/jobs/{i}").json()["status"]=="complete" for i in ids):break
                time.sleep(.01)
            self.assertEqual(c.get(f"/jobs/{ids[0]}/result").json()["result"]["keys"],["key"])
            self.assertEqual(c.get(f"/jobs/{ids[1]}/result").json()["result"]["rows"],1)
    def test_capacity(self):
        with TestClient(create_app(capacity=1)) as c:
            self.assertEqual(c.post("/batches",json={"jobs":[{"text":"a"},{"text":"b"}]}).status_code,503)
