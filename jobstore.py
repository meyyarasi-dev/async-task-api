import json
import sqlite3
from contextlib import closing
from collections import Counter
from hashlib import sha256
import re

def process(text,operation):
    if operation in ("json_summary","csv_summary"):
        from processors import transform
        return transform(text,operation)
    if operation=="checksum":
        return {"sha256":sha256(text.encode()).hexdigest(),"bytes":len(text.encode())}
    if operation=="normalize":
        return {"text":" ".join(text.split()).casefold()}
    tokens=re.findall(r"[a-zA-Z0-9]+",text.lower())
    return {"words":len(tokens),"unique":len(set(tokens)),"top_terms":Counter(tokens).most_common(5)}

class JobStore:
    def __init__(self,db=None):
        self.db=db
        self.jobs={}
        if db:
            with closing(sqlite3.connect(db)) as c:
                c.execute("CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,data TEXT)")
                for i,data in c.execute("SELECT * FROM jobs"):
                    self.jobs[i]=json.loads(data)
    def save(self,ident):
        if self.db:
            with closing(sqlite3.connect(self.db)) as c:
                c.execute("INSERT INTO jobs VALUES(?,?) ON CONFLICT(id) DO UPDATE SET data=excluded.data",(ident,json.dumps(self.jobs[ident])));c.commit()
    def transition(self,ident,status):
        j=self.jobs[ident]
        j["status"]=status
        j.setdefault("history",[]).append(status)
        self.save(ident)
