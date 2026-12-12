import re, glob, os, json, hashlib
from collections import defaultdict, Counter
def norm(s): return re.sub(r"\s+", "", re.sub(r"//.*|/\*[\s\S]*?\*/", "", s))
src = defaultdict(list)
for lab, sub in ((1, "reentrant"), (0, "safe")):
    for f in glob.glob(f"ressi/benchmarks/aggregated-benchmark/src/{sub}/*.sol"):
        src[hashlib.md5(norm(open(f, errors="ignore").read()).encode()).hexdigest()].append(lab)
rows = [json.loads(l) for l in open("results/ressi_rows.jsonl") if '"AGG"' in l]
st = defaultdict(list)
for r in rows:
    if r.get("m_wl"): st[r["m_wl"]].append(r["label"])
for name, G in (("TEXT (normalised source)", src), ("STRUCTURE (MANDO type-only graph)", st)):
    multi = [v for v in G.values() if len(v) > 1]
    print(f"\n== {name}: {sum(len(v) for v in G.values())} contracts → {len(G)} distinct")
    print(f"   groups with >1 contract: {len(multi)}, covering {sum(len(v) for v in multi)} contracts")
    print(f"   largest groups (size, labels): {[ (len(v), dict(Counter(v))) for v in sorted(multi, key=len, reverse=True)[:8] ]}")
