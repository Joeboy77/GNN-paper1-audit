import importlib.util, io, contextlib, json, csv, collections
spec = importlib.util.spec_from_file_location("z", "GNNSCVulDetector/tools/reentrancy/AutoExtractGraph.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
def g(p):
    with contextlib.redirect_stdout(io.StringIO()):
        try: return repr(m.generate_graph(p))
        except Exception as e: return "ERR " + type(e).__name__
rows = [json.loads(l) for l in open("mutants/manifest.jsonl")]
cache, out = {}, []
for r in rows:
    if r["orig"] not in cache: cache[r["orig"]] = g(r["orig"])
    o, mu = cache[r["orig"]], g(r["mutant"])
    usable = not o.startswith("ERR") and not o.endswith(", [])")
    out.append(dict(r, orig_usable=usable, mutant_err=mu.startswith("ERR"), unchanged=(o == mu)))
with open("results/mutation_zhuang.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
agg = collections.defaultdict(lambda: [0, 0, 0, 0])
for r in out:
    a = agg[(r["ds"], r["type"])]; a[0] += 1
    if r["orig_usable"]:
        a[1] += 1; a[2] += r["unchanged"]; a[3] += r["mutant_err"]
lines = ["dataset type      mutants  orig_usable  UNCHANGED(of usable)  mutant_errors"]
for (ds, t), (n, u, un, e) in sorted(agg.items()):
    lines.append("%-7s %-9s %7d  %11d  %8d (%5.1f%%)  %13d" % (ds, t, n, u, un, 100.0 * un / u if u else 0, e))
txt = "\n".join(lines); print(txt); open("results/mutation_zhuang_summary.txt", "w").write(txt + "\n")
