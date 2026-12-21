import tempfile,unittest,time,hashlib
from pathlib import Path
from fastapi.testclient import TestClient
from app import create_app
class DurableQueueTests(unittest.TestCase):
 def test_idempotency_and_recovery(self):
  with tempfile.TemporaryDirectory() as d:
   db=str(Path(d)/"jobs.db")
   with TestClient(create_app(db=db)) as c:
    payload={"text":"hello","operation":"checksum","idempotency_key":"one"}
    i=c.post("/jobs",json=payload).json()["id"]
    self.assertEqual(c.post("/jobs",json=payload).json()["id"],i)
    self.assertEqual(c.post("/jobs",json={**payload,"text":"other"}).status_code,409)
    for _ in range(50):
     job=c.get(f"/jobs/{i}").json()
     if job["status"]=="complete":break
     time.sleep(.02)
    self.assertEqual(job["result"]["sha256"],hashlib.sha256(b"hello").hexdigest())
   with TestClient(create_app(db=db)) as c:
    self.assertEqual(c.get("/stats").json()["states"]["complete"],1)
    self.assertEqual(c.get(f"/jobs/{i}").json()["history"],["queued","running","complete"])
 def test_normalize(self):
  with TestClient(create_app()) as c:
   i=c.post("/jobs",json={"operation":"normalize","text":"  HELLO   world "}).json()["id"]
   for _ in range(50):
    job=c.get(f"/jobs/{i}").json()
    if job["status"]=="complete":break
    time.sleep(.02)
   self.assertEqual(job["result"]["text"],"hello world")
