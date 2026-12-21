"""Run against a locally started application; creates only demonstration data."""
import os,json,time
import httpx

def show(data):
    print(json.dumps(data,indent=2,ensure_ascii=False))

def main():
    base=os.getenv("APP_URL","http://127.0.0.1:8000")
    with httpx.Client(base_url=base,timeout=70,headers={}) as client:
        def get(path):
            r=client.get(path);r.raise_for_status();return r.json()
        def post(path,payload=None):
            r=client.post(path,json=payload);r.raise_for_status();return r.json()
        ids=post("/batches",{"jobs":[{"text":"name,age\nAda,24","operation":"csv_summary"},{"text":"{\"ready\":true}","operation":"json_summary"}]})["ids"]
        for ident in ids:
            for attempt in range(100):
                job=get(f"/jobs/{ident}")
                if job["status"] in ("complete","failed","cancelled"):break
                time.sleep(.05)
            show(job)
        show(get("/queue/overview"))

if __name__=="__main__":
    main()
