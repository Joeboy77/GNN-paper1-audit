import json, sys
sys.argv = ["x"]
exec(open("mando_mut.py").read().split("rows = [json.loads")[0])
from networkx.algorithms.isomorphism import categorical_multiedge_match
def typed_multi(f, tag):
    base = os.path.basename(f); dc, dg = "/tmp/mc_" + tag, "/tmp/mg_" + tag
    g1, g2 = fresh(dc, base), fresh(dg, base)
    run(lambda: mcfg.extract_graph(f, dc)); run(lambda: mcg.extract_graph(f, dg))
    if not (os.path.exists(g1) and os.path.exists(g2)): return None, None
    g, _, e = run(lambda: merge(nx.read_gpickle(g1), nx.read_gpickle(g2)))
    if e: return None, None
    h = nx.MultiDiGraph()
    for n, d in g.nodes(data=True): h.add_node(n, t=str(d.get("node_type")))
    for u, v, d in g.edges(data=True): h.add_edge(u, v, e=et(d))
    par = sum(1 for u, v in set(h.edges()) if h.number_of_edges(u, v) > 1)
    return h, (type(g).__name__, par)
def same_multi(a, b):
    r, _, e = run(lambda: nx.is_isomorphic(a, b, node_match=categorical_node_match("t", None),
                                         edge_match=categorical_multiedge_match("e", None)), timeout=120)
    return "timeout" if e else r
pairs = [("audit/audit_tests/old_vuln.sol", "audit/audit_tests/old_fixed_cei.sol"),
         ("audit/audit_tests/old_vuln.sol", "audit/audit_tests/old_nocall.sol")]
pairs += [("audit/audit_tests/extended/%s_vuln.sol" % k, "audit/audit_tests/extended/%s_fixed.sol" % k) for k in ("cross", "multi", "internal", "nested")]
M = [json.loads(l) for l in open("results/mutation_mando.jsonl")]
pairs += [(r["orig"], r["mutant"]) for r in M if r.get("unchanged") is True]
print("pairs previously reported IDENTICAL by MANDO:", len(pairs))
still = 0; types = set(); withpar = 0
for a, b in pairs:
    ga, ia = typed_multi(a, "a"); gb, ib = typed_multi(b, "b")
    if ga is None or gb is None: print("  build failed:", b); continue
    types.add(ia[0]); withpar += (ia[1] > 0 or ib[1] > 0)
    s = same_multi(ga, gb); still += (s is True)
    if s is not True: print("  CHANGED with parallel edges:", os.path.basename(a), "vs", os.path.basename(b), s)
print("merged graph class:", types, "| pairs where a graph has parallel edges:", withpar)
print("still IDENTICAL with all parallel edges kept: %d / %d" % (still, len(pairs)))
