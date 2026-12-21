import json,csv
from io import StringIO
from collections import Counter

def transform(text,operation):
    if operation=="json_summary":
        obj=json.loads(text)
        return {"type":type(obj).__name__,"size":len(obj) if isinstance(obj,(dict,list,str)) else None,
            "keys":sorted(obj)[:100] if isinstance(obj,dict) else []}
    if operation=="csv_summary":
        rows=list(csv.reader(StringIO(text),strict=True))
        if not rows or not rows[0]:raise ValueError("CSV header required")
        widths=Counter(len(r) for r in rows[1:])
        return {"columns":rows[0],"rows":len(rows)-1,"malformed_rows":sum(c for w,c in widths.items() if w!=len(rows[0]))}
    raise ValueError("Unknown operation")
