import os, glob, importlib.util
import networkx as nx
VARIANTS = {"as_published": "ge-sc/process_graphs/control_flow_graph_generator.py",
            "path_fixed":   "audit/cfg_generator_fixed.py"}
TESTS = sorted(glob.glob("audit/audit_tests/*.sol"))
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
for name, path in VARIANTS.items():
    print("\n##########", name)
    m = load(name, path)
    outdir = f"/tmp/out_{name}"; os.makedirs(outdir, exist_ok=True)
    for t in TESTS:
        f = os.path.basename(t); gp = os.path.join(outdir, f)
        if os.path.exists(gp): os.remove(gp)
        try:
            r = m.extract_graph(t, outdir)
        except Exception as ex:
            print(f"{f} | CRASH {type(ex).__name__}: {ex}"); continue
        print(f"{f} | pragma->solc {m.get_solc_version(t)} | returned {type(r).__name__}")
        if not os.path.exists(gp):
            print("   NO GRAPH"); continue
        g = nx.read_gpickle(gp)
        print(f"   nodes: {g.number_of_nodes()} | edges: {g.number_of_edges()}")
        for n, d in sorted(g.nodes(data=True), key=lambda x: str(x[0])):
            print("   ", d.get("node_type"), "|", d.get("node_expression"))
