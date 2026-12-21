import asyncio
import os
from contextlib import asynccontextmanager,suppress
from uuid import uuid4
from typing import Literal
from itertools import count
from fastapi import FastAPI,HTTPException
from pydantic import BaseModel,Field
from jobstore import JobStore,process

class JobInput(BaseModel):
    text:str=Field(min_length=1,max_length=40000)
    operation:Literal["analyze","checksum","normalize","json_summary","csv_summary"]="analyze"
    priority:int=Field(default=5,ge=1,le=10)
    idempotency_key:str|None=Field(default=None,max_length=100)

def create_app(capacity=20,workers=2,db=None):
    store=JobStore(db);jobs=store.jobs
    queue=asyncio.PriorityQueue(maxsize=capacity);sequence=count()
    def enqueue(ident):
        queue.put_nowait((jobs[ident]["priority"],next(sequence),ident))
    async def worker():
        while True:
            _,_,ident=await queue.get()
            try:
                j=jobs[ident]
                if j["status"]!="queued":continue
                store.transition(ident,"running")
                result=await asyncio.to_thread(process,j["text"],j["operation"])
                if j["status"]!="cancelled":
                    j["result"]=result;store.transition(ident,"complete")
            except Exception:
                store.transition(ident,"failed")
            finally:queue.task_done()
    @asynccontextmanager
    async def lifespan(app):
        for ident,j in jobs.items():
            if j["status"] in ("queued","running"):
                if queue.full():store.transition(ident,"failed")
                else:store.transition(ident,"queued");enqueue(ident)
        tasks=[asyncio.create_task(worker()) for _ in range(workers)]
        try:yield
        finally:
            for t in tasks:t.cancel()
            for t in tasks:
                with suppress(asyncio.CancelledError):await t
    app=FastAPI(title="Async Task API",lifespan=lifespan)
    def require(ident):
        if ident not in jobs:raise HTTPException(404,"Job not found")
        return jobs[ident]
    def summary(ident,j):
        return {"id":ident,"status":j["status"],"result":j["result"],"operation":j["operation"],"priority":j["priority"],"history":j["history"]}
    @app.get("/health")
    async def health():return {"status":"ok","queued":queue.qsize(),"workers":workers}
    @app.post("/jobs",status_code=202)
    async def submit(p:JobInput):
        if p.idempotency_key:
            for ident,j in jobs.items():
                if j["idempotency_key"]==p.idempotency_key:
                    if any(j[k]!=getattr(p,k) for k in ("text","operation","priority")):raise HTTPException(409,"Idempotency key already used")
                    return {"id":ident,"status":j["status"]}
        if queue.full() or len(jobs)>=1000:raise HTTPException(503,"Capacity reached")
        ident=uuid4().hex;jobs[ident]={**p.model_dump(),"status":"queued","result":None,"history":["queued"]}
        store.save(ident);enqueue(ident);return {"id":ident,"status":"queued"}
    @app.get("/jobs")
    async def listing(status:str|None=None,offset:int=0,limit:int=50):
        items=[summary(i,j) for i,j in reversed(list(jobs.items())) if status is None or j["status"]==status]
        return {"total":len(items),"items":items[max(0,offset):max(0,offset)+max(1,min(100,limit))]}
    @app.get("/jobs/{ident}")
    async def status(ident:str):return summary(ident,require(ident))
    @app.post("/jobs/{ident}/cancel")
    async def cancel(ident:str):
        j=require(ident)
        if j["status"] not in ("queued","running"):raise HTTPException(409,"Job already terminal")
        store.transition(ident,"cancelled");return {"status":"cancelled"}
    @app.post("/jobs/{ident}/retry",status_code=202)
    async def retry(ident:str):
        j=require(ident)
        if j["status"]!="failed":raise HTTPException(409,"Only failed jobs may be retried")
        if queue.full():raise HTTPException(503,"Capacity reached")
        j["result"]=None;store.transition(ident,"queued");enqueue(ident)
        return {"status":"queued","id":ident}
    @app.get("/stats")
    async def stats():
        return {"total":len(jobs),"states":{s:sum(j["status"]==s for j in jobs.values()) for s in ("queued","running","complete","failed","cancelled")}}
    from batch_jobs import install_batch
    install_batch(app,JobInput,jobs,queue,enqueue,store,summary)
    return app
app=create_app(db=os.getenv("JOBS_DB","jobs.db"))
