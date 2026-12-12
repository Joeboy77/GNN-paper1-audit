import os, glob, csv, io, signal, contextlib, importlib.util
from collections import Counter, defaultdict
import networkx as nx
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
Z = {"GNNSCVulDetector": "GNNSCVulDetector/tools/reentrancy/AutoExtractGraph.py",
     "CGE": "GPSCVulDetector/graph_extractor_example/GraphExtractor.py",
     "AME": "AMEVulDetector/graph_generator_example/GraphGenerator.py"}
zm = {k: load(k, p) for k, p in Z.items()}
mpub = load("mpub", "ge-sc/process_graphs/control_flow_graph_generator.py")
mcfg = load("mcfg", "audit/cfg_generator_fixed.py")
mcg  = load("mcg",  "audit/cg_generator_fixed.py")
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
files = sorted(glob.glob("smartbugs-curated/dataset/*/*.sol"))
rows = []
for i, f in enumerate(files):
    cat, base = f.split("/")[-2], os.path.basename(f)
    ver = mcfg.get_solc_version(f)
    for name, m in zm.items():
        r, out, err = run(lambda: m.generate_graph(f))
        if err: rows.append([base, cat, ver, name, "error", "", "", err])
        else:
            n, e = len(r[0]), len(r[1])
            rows.append([base, cat, ver, name, "graph" if e > 0 else "empty", n, e, ""])
    gp = fresh("/tmp/cov_pub", base)
    r, out, err = run(lambda: mpub.extract_graph(f, "/tmp/cov_pub"))
    rows.append([base, cat, ver, "MANDO_published", "graph" if os.path.exists(gp) else ("error" if err else "failed"),
                 "", "", err or out.strip().replace("\n", " ")[:120]])
    g1, g2 = fresh("/tmp/cov_cfg", base), fresh("/tmp/cov_cg", base)
    r1, o1, e1 = run(lambda: mcfg.extract_graph(f, "/tmp/cov_cfg"))
    r2, o2, e2 = run(lambda: mcg.extract_graph(f, "/tmp/cov_cg"))
    if os.path.exists(g1) and os.path.exists(g2):
        g = nx.read_gpickle(g1)
        rows.append([base, cat, ver, "MANDO_pathfixed", "graph", g.number_of_nodes(), g.number_of_edges(), ""])
    else:
        rows.append([base, cat, ver, "MANDO_pathfixed", "error" if (e1 or e2) else "failed", "", "",
                     (e1 or e2 or (o1 + o2).strip().replace("\n", " "))[:120]])
    print(f"[{i+1}/{len(files)}] {cat}/{base}", flush=True)
os.makedirs("results", exist_ok=True)
with open("results/coverage_smartbugs.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["file", "category", "solc", "extractor", "outcome", "nodes", "edges", "error"]); w.writerows(rows)
print("\n===== OUTCOMES (all 143 contracts) =====")
by = defaultdict(Counter)
for r in rows: by[r[3]][r[4]] += 1
for ex, c in by.items(): print(f"{ex:18s}", dict(c))
print("\n===== OUTCOMES (reentrancy category only) =====")
by = defaultdict(Counter)
for r in rows:
    if r[1] == "reentrancy": by[r[3]][r[4]] += 1
for ex, c in by.items(): print(f"{ex:18s}", dict(c))
print("\n===== Most common errors =====")
for (ex, msg), k in Counter((r[3], r[7][:80]) for r in rows if r[7]).most_common(8): print(k, ex, "|", msg)
