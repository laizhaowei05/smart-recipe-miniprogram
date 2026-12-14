import io, json
from build_paper import toc_entries
titles = [t for lvl, t in toc_entries()]
rows = [l.split("\t",2) for l in io.open("measure_final.tsv", encoding="utf-8").read().splitlines() if l.strip()]
rows = [(int(a), b, c.strip()) for a,b,c in rows]
body_start = next(pg for pg,st,tx in rows if st.startswith("标题 1") and tx=="引言")
cur = json.load(open("toc_pages.json", encoding="utf-8"))
bad = []
for t in titles[1:]:
    hit = [pg for pg,st,tx in rows if st.startswith("标题") and tx==t]
    if hit and cur.get(t) != str(hit[-1] - body_start + 1):
        bad.append((t, cur.get(t), hit[-1] - body_start + 1))
print("body_start", body_start, "mismatch:", bad)
# 封面核验
for pg,st,tx in rows[:12]:
    print(pg, tx[:60])
