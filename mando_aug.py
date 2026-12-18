# Reviewer 3.6: do a few semantic node features separate the pairs MANDO's type-only view collapses?
exec(open("mando_mut.py").read().split("rows = [json.loads")[0])
import json, re
from collections import Counter
CALL = re.compile(r"HIGH_LEVEL_CALL|LOW_LEVEL_CALL|\bTRANSFER\b|\bSEND\b")
def graph(f, tag):
    base = os.path.basename(f); dc, dg = "/tmp/ac_" + tag, "/tmp/ag_" + tag
    g1, g2 = fresh(dc, base), fresh(dg, base)
    run(lambda: mcfg.extract_graph(f, dc)); run(lambda: mcg.extract_graph(f, dg))
    if not (os.path.exists(g1) and os.path.exists(g2)): return None
    g, _, e = run(lambda: merge(nx.read_gpickle(g1), nx.read_gpickle(g2)))
    return None if e else g
def view(g, mode):
    h = nx.DiGraph()
    for n, d in g.nodes(data=True):
        ir = str(d.get("node_irs", "")); t = str(d.get("node_type"))
        if mode in ("A", "B"): t += "|call" if CALL.search(ir) else ""
        if mode == "B": t += "|assign" if ":=" in ir else ""
        h.add_node(n, t=t)
    for u, v, d in g.edges(data=True): h.add_edge(u, v, e=et(d))
    return h
R = [json.loads(l) for l in open("results/mutation_mando.jsonl")]
todo = [r for r in R if r.get("unchanged") is True]
print(len(todo), "pairs identical under type-only view:", dict(Counter((r["ds"], r["type"]) for r in todo)))
out = open("results/mando_aug.jsonl", "w"); cache = {}
for r in todo:
    if r["orig"] not in cache: cache[r["orig"]] = graph(r["orig"], "o")
    go, gm = cache[r["orig"]], graph(r["mutant"], "m")
    rec = dict(ds=r["ds"], type=r["type"], orig=r["orig"], mutant=r["mutant"])
    for mode in ("T", "A", "B"):
        rec[mode] = None if go is None or gm is None else same(view(go, mode), view(gm, mode))
    out.write(json.dumps(rec) + "\n"); out.flush()
    print(r["type"], os.path.basename(r["mutant"])[:30], "identical? type:", rec["T"], "| +call:", rec["A"], "| +call+assign:", rec["B"], flush=True)
out.close()
A = [json.loads(l) for l in open("results/mando_aug.jsonl")]
for k in sorted({(a["ds"], a["type"]) for a in A}):
    S = [a for a in A if (a["ds"], a["type"]) == k]
    print(k, "still identical -> type-only:", sum(a["T"] is True for a in S), "| +call:", sum(a["A"] is True for a in S), "| +call+assign:", sum(a["B"] is True for a in S), "of", len(S))
