import os, re, glob, json, io, signal, hashlib, contextlib, importlib.util
import networkx as nx
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
zm   = load("z", "GNNSCVulDetector/tools/reentrancy/AutoExtractGraph.py")
mpub = load("mpub", "ge-sc/process_graphs/control_flow_graph_generator.py")
mcfg = load("mcfg", "audit/cfg_generator_fixed.py")
mcg  = load("mcg",  "audit/cg_generator_fixed.py")
comb = load("comb", "ge-sc/process_graphs/combination_call_graph_and_control_flow_graph_helper.py")
et = lambda d: str(d.get("edge_type", d.get("label", "")))
class TO(Exception): pass
def _h(s, f): raise TO()
signal.signal(signal.SIGALRM, _h)
def run(fn, timeout=120):
    buf = io.StringIO(); signal.alarm(timeout)
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            r = fn()
        return r, buf.getvalue(), ""
    except TO: return None, buf.getvalue(), "TIMEOUT"
    except Exception as e: return None, buf.getvalue(), f"{type(e).__name__}: {str(e)[:120]}"
    finally: signal.alarm(0)
def fresh(d, base):
    os.makedirs(d, exist_ok=True); p = os.path.join(d, base)
    if os.path.exists(p): os.remove(p)
    return p
def merge(cfg, cg):
    mp = comb.mapping_cfg_and_cg_node_labels(cfg, cg)
    g = comb.add_new_cfg_edges_from_call_graph(cfg, mp, cg)
    comb.update_cfg_node_types_by_call_graph_node_types(g, mp); return g
DATA = []
for f in sorted(glob.glob("ressi/benchmarks/RSD/src/*.sol")):
    n = os.path.basename(f)[:-4]; mt = re.match(r"(.+)_(ree|safe)(\d+)$", n)
    DATA.append(("RSD", n, f, 1 if mt and mt.group(2) == "ree" else 0, mt.group(1) if mt else n))
for lab, sub in ((1, "reentrant"), (0, "safe")):
    for f in sorted(glob.glob(f"ressi/benchmarks/aggregated-benchmark/src/{sub}/*.sol")):
        DATA.append(("AGG", os.path.basename(f)[:-4], f, lab, ""))
print("contracts:", len(DATA), flush=True)
OUT = "results/ressi_rows.jsonl"; os.makedirs("results", exist_ok=True)
done = set()
if os.path.exists(OUT):
    for line in open(OUT): r = json.loads(line); done.add((r["ds"], r["name"]))
for i, (ds, name, f, lab, grp) in enumerate(DATA):
    if (ds, name) in done: continue
    base = os.path.basename(f)
    row = dict(ds=ds, name=name, label=lab, group=grp, solc=mcfg.get_solc_version(f))
    r, out, err = run(lambda: zm.generate_graph(f))
    if err: row.update(z_outcome="error", z_err=err, z_sig="")
    else:
        nodes, edges = r
        row.update(z_outcome="graph" if edges else "empty", z_nodes=len(nodes), z_edges=len(edges),
                   z_sig=hashlib.md5(repr((sorted(map(repr, nodes)), sorted(map(repr, edges)))).encode()).hexdigest())
    gp = fresh("/tmp/rp", base); run(lambda: mpub.extract_graph(f, "/tmp/rp"))
    row["mpub"] = "graph" if os.path.exists(gp) else "failed"
    g1, g2 = fresh("/tmp/rc", base), fresh("/tmp/rg", base)
    r1, o1, e1 = run(lambda: mcfg.extract_graph(f, "/tmp/rc"))
    r2, o2, e2 = run(lambda: mcg.extract_graph(f, "/tmp/rg"))
    if os.path.exists(g1) and os.path.exists(g2):
        cfg, cg = nx.read_gpickle(g1), nx.read_gpickle(g2)
        g, o3, e3 = run(lambda: merge(cfg, cg))
        if e3: row.update(m_outcome="error", m_err=e3)
        else:
            h = nx.DiGraph()
            for n, d in g.nodes(data=True): h.add_node(n, t=str(d.get("node_type")))
            for u, v, d in g.edges(data=True): h.add_edge(u, v, e=et(d))
            gd = f"results/graphs_typed/{ds}"; os.makedirs(gd, exist_ok=True)
            nx.write_gpickle(h, f"{gd}/{name}.gpickle")
            row.update(m_outcome="graph", m_nodes=g.number_of_nodes(), m_edges=g.number_of_edges(),
                       m_wl=nx.weisfeiler_lehman_graph_hash(h, node_attr="t", edge_attr="e", iterations=5))
    else:
        row.update(m_outcome="error" if (e1 or e2) else "failed", m_err=(e1 or e2 or (o1 + o2).strip())[:150])
    with open(OUT, "a") as fh: fh.write(json.dumps(row) + "\n")
    print(f"[{i+1}/{len(DATA)}] {ds} {name} z={row['z_outcome']} mando={row['m_outcome']}", flush=True)
print("DONE", flush=True)
