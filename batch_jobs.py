from fastapi import HTTPException
from pydantic import BaseModel,Field
from uuid import uuid4

def install_batch(app,JobInput,jobs,queue,enqueue,store,summary):
    class Batch(BaseModel):
        jobs:list[JobInput]=Field(min_length=1,max_length=20)
    @app.post("/batches",status_code=202)
    async def batch(p:Batch):
        if queue.qsize()+len(p.jobs)>queue.maxsize or len(jobs)+len(p.jobs)>1000:
            raise HTTPException(503,"Batch exceeds available capacity")
        used={j["idempotency_key"] for j in jobs.values() if j.get("idempotency_key")}
        keys=[j.idempotency_key for j in p.jobs if j.idempotency_key]
        if len(set(keys))!=len(keys) or used.intersection(keys):raise HTTPException(409,"Duplicate idempotency key")
        results=[]
        for item in p.jobs:
            ident=uuid4().hex
            jobs[ident]={**item.model_dump(),"status":"queued","result":None,"history":["queued"]}
            store.save(ident);enqueue(ident);results.append(ident)
        return {"ids":results}
    @app.get("/jobs/{ident}/result")
    async def result(ident:str):
        if ident not in jobs:raise HTTPException(404,"Job not found")
        j=jobs[ident]
        if j["status"]!="complete":raise HTTPException(409,"Result not ready")
        return {"id":ident,"result":j["result"]}
    @app.get("/queue/overview")
    async def overview():
        return {"capacity":queue.maxsize,"queued":queue.qsize(),
            "operations":{op:sum(j["operation"]==op for j in jobs.values()) for op in sorted({j["operation"] for j in jobs.values()})}}
