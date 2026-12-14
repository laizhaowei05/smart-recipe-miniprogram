import io, json
from build_paper import toc_entries
titles = [t for lvl, t in toc_entries()]
rows = [l.split("\t",2) for l in io.open("measure_tmp.tsv", encoding="utf-8").read().splitlines() if l.strip()]
rows = [(int(a), b, c.strip()) for a,b,c in rows]
def roman(n):
    out=""
    for v,r in [(10,'x'),(9,'ix'),(5,'v'),(4,'iv'),(1,'i')]:
        while n>=v: out+=r; n-=v
    return out
abs_page = next(pg for pg,st,tx in rows if tx.replace("　","")=="摘要" and pg>1)
body_start = next(pg for pg,st,tx in rows if st.startswith("标题 1") and tx=="引言")
new = {"摘要": roman(abs_page-1)}
missing=[]
for t in titles[1:]:
    hit = [pg for pg,st,tx in rows if st.startswith("标题") and tx==t]
    if not hit: missing.append(t); continue
    new[t] = str(hit[-1] - body_start + 1)
old = json.load(open("toc_pages.json", encoding="utf-8"))
diff = {k:(old.get(k), new.get(k)) for k in new if old.get(k)!=new.get(k)}
print("body_start", body_start, "missing", missing, "changed", diff)
json.dump(new, open("toc_pages.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
