import os, glob, importlib.util
import networkx as nx
spec = importlib.util.spec_from_file_location("fx", "audit/cfg_generator_fixed.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
TESTS = sorted(glob.glob("audit/audit_tests/*.sol"))
outdir = "/tmp/out_types"; os.makedirs(outdir, exist_ok=True)
hashes = {}
for t in TESTS:
    f = os.path.basename(t); gp = os.path.join(outdir, f)
    if os.path.exists(gp): os.remove(gp)
    m.extract_graph(t, outdir)
    if not os.path.exists(gp):
        print(f, "NO GRAPH"); continue
    g = nx.read_gpickle(gp)
    first = next(iter(g.edges(data=True)), None)
    if first and not hashes: print("edge attribute keys:", list(first[2].keys()))
    et = lambda d: str(d.get("edge_type", d.get("label", "")))
    h = nx.DiGraph()
    for n, d in g.nodes(data=True): h.add_node(n, t=str(d.get("node_type")))
    for u, v, d in g.edges(data=True): h.add_edge(u, v, e=et(d))
    hashes[f] = nx.weisfeiler_lehman_graph_hash(h, node_attr="t", edge_attr="e")
    print(f"\n== {f} | nodes {g.number_of_nodes()} edges {g.number_of_edges()} | TYPE-ONLY HASH {hashes[f]}")
    for u, v, d in g.edges(data=True):
        a = g.nodes[u].get("node_expression") or g.nodes[u].get("node_type")
        b = g.nodes[v].get("node_expression") or g.nodes[v].get("node_type")
        print(f"   {a}  --{et(d)}-->  {b}")
print("\n##### Groups that are IDENTICAL as the model sees them (type-only):")
groups = {}
for f, hv in hashes.items(): groups.setdefault(hv, []).append(f)
for hv, fs in groups.items(): print(f"  {hv[:12]}: {fs}")
