import os, glob, itertools, importlib.util
import networkx as nx
from networkx.algorithms.isomorphism import categorical_node_match, categorical_edge_match
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
cfgm = load("cfg", "audit/cfg_generator_fixed.py")
cgm  = load("cg",  "audit/cg_generator_fixed.py")
comb = load("comb", "ge-sc/process_graphs/combination_call_graph_and_control_flow_graph_helper.py")
et = lambda d: str(d.get("edge_type", d.get("label", "")))
TESTS = sorted(glob.glob("audit/audit_tests/*.sol"))
for d in ("/tmp/full_cfg", "/tmp/full_cg"): os.makedirs(d, exist_ok=True)
typed = {}
for t in TESTS:
    f = os.path.basename(t)
    for d in ("/tmp/full_cfg", "/tmp/full_cg"):
        p = os.path.join(d, f)
        if os.path.exists(p): os.remove(p)
    rc = cfgm.extract_graph(t, "/tmp/full_cfg"); rg = cgm.extract_graph(t, "/tmp/full_cg")
    print(f"\n== {f} | cfg returned {rc} | cg returned {rg}")
    if not (os.path.exists(f"/tmp/full_cfg/{f}") and os.path.exists(f"/tmp/full_cg/{f}")):
        print("   MISSING GRAPH"); continue
    cfg = nx.read_gpickle(f"/tmp/full_cfg/{f}"); cg = nx.read_gpickle(f"/tmp/full_cg/{f}")
    print("   CALL GRAPH nodes:", [(dd.get("label"), dd.get("node_type")) for _, dd in cg.nodes(data=True)])
    print("   CALL GRAPH edges:", [(cg.nodes[u].get("label"), et(dd), cg.nodes[v].get("label")) for u, v, dd in cg.edges(data=True)])
    mp = comb.mapping_cfg_and_cg_node_labels(cfg, cg)
    merged = comb.add_new_cfg_edges_from_call_graph(cfg, mp, cg)
    comb.update_cfg_node_types_by_call_graph_node_types(merged, mp)
    print(f"   MERGED: nodes {merged.number_of_nodes()} edges {merged.number_of_edges()}")
    for u, v, dd in merged.edges(data=True):
        if et(dd) != "next":
            a = merged.nodes[u].get("node_expression") or merged.nodes[u].get("label")
            b = merged.nodes[v].get("node_expression") or merged.nodes[v].get("label")
            print(f"     added: {a} --{et(dd)}--> {b}")
    h = nx.DiGraph()
    for n, dd in merged.nodes(data=True): h.add_node(n, t=str(dd.get("node_type")))
    for u, v, dd in merged.edges(data=True): h.add_edge(u, v, e=et(dd))
    typed[f] = h
    print("   TYPE-ONLY HASH", nx.weisfeiler_lehman_graph_hash(h, node_attr="t", edge_attr="e"))
print("\n##### EXACT isomorphism (type-only, node type + edge type must match):")
nm, em = categorical_node_match("t", None), categorical_edge_match("e", None)
for a, b in itertools.combinations(sorted(typed), 2):
    if nx.is_isomorphic(typed[a], typed[b], node_match=nm, edge_match=em):
        print(f"  IDENTICAL: {a}  ==  {b}")
