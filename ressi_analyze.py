import json, itertools
from collections import Counter, defaultdict
import networkx as nx
from networkx.algorithms.isomorphism import categorical_node_match, categorical_edge_match
rows = [json.loads(l) for l in open("results/ressi_rows.jsonl")]
print("rows:", len(rows), "| by dataset/label:", Counter((r["ds"], r["label"]) for r in rows))
for ds in ("RSD", "AGG"):
    R = [r for r in rows if r["ds"] == ds]
    print(f"\n===== {ds}: COVERAGE (label 1 = reentrant, 0 = safe) =====")
    for key, nm in (("z_outcome", "Zhuang family"), ("mpub", "MANDO published"), ("m_outcome", "MANDO path-fixed")):
        for lab in (1, 0): print(f"  {nm:17s} label {lab}: {dict(Counter(r[key] for r in R if r['label'] == lab))}")
    ree = [r for r in R if r["label"] == 1]
    print(f"  Reentrant contracts with NO usable Zhuang graph: {sum(r['z_outcome'] != 'graph' for r in ree)}/{len(ree)}")
    print(f"  Reentrant contracts with NO MANDO (path-fixed) graph: {sum(r['m_outcome'] != 'graph' for r in ree)}/{len(ree)}")
    print(f"\n===== {ds}: REPRESENTATION CEILING (identical input, different labels) =====")
    for key, nm in (("z_sig", "Zhuang family"), ("m_wl", "MANDO path-fixed")):
        S = [r for r in R if r.get(key)]
        cls = defaultdict(Counter)
        for r in S: cls[r[key]][r["label"]] += 1
        mixed = [c for c in cls.values() if len(c) == 2]
        best = sum(max(c.values()) for c in cls.values())
        print(f"  {nm:17s}: {len(S)} graphs, {len(cls)} distinct inputs, {len(mixed)} mixed-label inputs "
              f"covering {sum(sum(c.values()) for c in mixed)} contracts | MAX POSSIBLE ACCURACY = {best}/{len(S) or 0} = {(best/len(S) if S else 0):.3f}")
print("\n===== RSD: VULNERABLE vs SAFE PAIRS (same scenario) =====")
R = [r for r in rows if r["ds"] == "RSD"]
grp = defaultdict(list)
for r in R: grp[r["group"]].append(r)
nm, em = categorical_node_match("t", None), categorical_edge_match("e", None)
tot = zid = mid = meval = 0; ex = []
for g, rs in sorted(grp.items()):
    for a, b in itertools.product([r for r in rs if r["label"] == 1], [r for r in rs if r["label"] == 0]):
        tot += 1
        zsame = bool(a.get("z_sig")) and a.get("z_sig") == b.get("z_sig"); zid += zsame
        msame = None
        if a["m_outcome"] == "graph" and b["m_outcome"] == "graph":
            meval += 1
            ga = nx.read_gpickle(f"results/graphs_typed/RSD/{a['name']}.gpickle")
            gb = nx.read_gpickle(f"results/graphs_typed/RSD/{b['name']}.gpickle")
            msame = nx.is_isomorphic(ga, gb, node_match=nm, edge_match=em); mid += msame
        if zsame or msame: ex.append(f"{a['name']} vs {b['name']}: Zhuang={'SAME' if zsame else 'diff'} MANDO={'SAME' if msame else ('diff' if msame is False else 'n/a')}")
print(f"  pairs: {tot}")
print(f"  Zhuang identical input: {zid}/{tot}")
print(f"  MANDO identical input (exact isomorphism): {mid}/{meval} evaluable")
print("  examples:"); [print("   ", e) for e in ex[:25]]
