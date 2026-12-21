import unittest,time
from fastapi.testclient import TestClient
from app import create_app
class AsyncTests(unittest.TestCase):
 def test_job_processing(self):
  with TestClient(create_app()) as c:
   response=c.post("/jobs",json={"text":"Python python async"});self.assertEqual(response.status_code,202)
   path="/jobs/"+response.json()["id"]
   for _ in range(50):
    j=c.get(path).json()
    if j["status"]=="complete":break
    time.sleep(.02)
   self.assertEqual(j["status"],"complete")
   self.assertEqual(j["result"]["words"],3)
   self.assertEqual(j["result"]["unique"],2)
 def test_unknown_job(self):
  with TestClient(create_app()) as c:self.assertEqual(c.get("/jobs/missing").status_code,404)
