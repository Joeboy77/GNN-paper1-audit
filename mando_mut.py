import os, json, csv, collections, io, signal, contextlib, importlib.util
import networkx as nx
from networkx.algorithms.isomorphism import categorical_node_match, categorical_edge_match
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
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
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf): r = fn()
        return r, buf.getvalue(), ""
    except TO: return None, buf.getvalue(), "TIMEOUT"
    except Exception as e: return None, buf.getvalue(), "%s: %s" % (type(e).__name__, str(e)[:120])
    finally: signal.alarm(0)
def fresh(d, base):
    os.makedirs(d, exist_ok=True); p = os.path.join(d, base)
    if os.path.exists(p): os.remove(p)
    return p
def merge(cfg, cg):
    mp = comb.mapping_cfg_and_cg_node_labels(cfg, cg)
    g = comb.add_new_cfg_edges_from_call_graph(cfg, mp, cg)
    comb.update_cfg_node_types_by_call_graph_node_types(g, mp); return g
def typed(f, tag):
    base = os.path.basename(f); dc, dg = "/tmp/mc_" + tag, "/tmp/mg_" + tag
    g1, g2 = fresh(dc, base), fresh(dg, base)
    _, o1, e1 = run(lambda: mcfg.extract_graph(f, dc))
    _, o2, e2 = run(lambda: mcg.extract_graph(f, dg))
    if not (os.path.exists(g1) and os.path.exists(g2)):
        return None, ((e1 or e2 or (o1 + o2).strip())[:150] or "failed")
    cfg, cg = nx.read_gpickle(g1), nx.read_gpickle(g2)
    g, _, e3 = run(lambda: merge(cfg, cg))
    if e3: return None, e3
    h = nx.DiGraph()
    for n, d in g.nodes(data=True): h.add_node(n, t=str(d.get("node_type")))
    for u, v, d in g.edges(data=True): h.add_edge(u, v, e=et(d))
    return h, ""
wl = lambda h: nx.weisfeiler_lehman_graph_hash(h, node_attr="t", edge_attr="e", iterations=5)
def same(a, b):
    if wl(a) != wl(b): return False
    r, _, e = run(lambda: nx.is_isomorphic(a, b, node_match=categorical_node_match("t", None),
                                         edge_match=categorical_edge_match("e", None)), timeout=60)
    return "timeout" if e else r
rows = [json.loads(l) for l in open("mutants/manifest.jsonl")]
OUT = "results/mutation_mando.jsonl"; done = set()
if os.path.exists(OUT):
    for l in open(OUT): done.add(json.loads(l)["mutant"])
cache = {}
for i, r in enumerate(rows):
    if r["mutant"] in done: continue
    if r["orig"] not in cache: cache[r["orig"]] = typed(r["orig"], "o")
    ho, eo = cache[r["orig"]]; hm, em = typed(r["mutant"], "m")
    rec = dict(r, orig_ok=ho is not None, mut_ok=hm is not None, err=(eo or em)[:150])
    if ho is not None and hm is not None:
        rec.update(unchanged=same(ho, hm), o_nodes=ho.number_of_nodes(), m_nodes=hm.number_of_nodes())
    with open(OUT, "a") as fh: fh.write(json.dumps(rec) + "\n")
    print("[%d/%d] %s %s %s ok=%s/%s unchanged=%s" % (i + 1, len(rows), r["ds"], r["type"],
          os.path.basename(r["mutant"]), rec["orig_ok"], rec["mut_ok"], rec.get("unchanged")), flush=True)
# ---- summary: MANDO + Zhuang on compile-valid mutants ----
M = {}
for l in open(OUT): x = json.loads(l); M[x["mutant"]] = x
Z = {x["mutant"]: x for x in csv.DictReader(open("results/mutation_zhuang.csv"))}
S = collections.defaultdict(lambda: collections.Counter())
for k, x in M.items():
    c = S[(x["ds"], x["type"])]; c["mutants"] += 1
    if not x["orig_ok"]: continue
    c["orig_ok"] += 1
    if not x["mut_ok"]: c["invalid"] += 1; continue
    c["valid"] += 1; c["m_unch"] += (x.get("unchanged") is True)
    z = Z.get(k)
    if z and z["orig_usable"] == "True":
        c["z_n"] += 1; c["z_unch"] += (z["unchanged"] == "True")
pct = lambda a, b: "%d/%d (%.1f%%)" % (a, b, 100.0 * a / b) if b else "0/0"
L = ["dataset type      mutants orig_ok invalid valid | MANDO unchanged | Zhuang unchanged (valid only)"]
for (ds, t), c in sorted(S.items()):
    L.append("%-7s %-9s %7d %7d %7d %5d | %15s | %s" % (ds, t, c["mutants"], c["orig_ok"], c["invalid"], c["valid"],
             pct(c["m_unch"], c["valid"]), pct(c["z_unch"], c["z_n"])))
txt = "\n".join(L); print(txt); open("results/mutation_summary.txt", "w").write(txt + "\n")
