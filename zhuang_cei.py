import importlib.util, io, contextlib, glob, os
EX = {"GNNSCVulDetector": glob.glob("GNNSCVulDetector/**/AutoExtractGraph.py", recursive=True),
      "CGE": glob.glob("GPSCVulDetector/**/GraphExtractor.py", recursive=True),
      "AME": glob.glob("AMEVulDetector/**/GraphGenerator.py", recursive=True)}
T = "audit/audit_tests/"
FILES = ["old_vuln.sol", "old_fixed_cei.sol", "old_nocall.sol", "old_guard_nonReentrant.sol"]
out = []
for name, paths in EX.items():
    path = [p for p in paths if "reentrancy" in p.lower()] or paths
    spec = importlib.util.spec_from_file_location(name, path[0]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    res = {}
    for f in FILES:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try: r = m.generate_graph(T + f)
            except Exception as e: r = "ERROR " + repr(e)
        res[f] = (repr(r), buf.getvalue())
    out.append(f"== {name} ({path[0]})")
    for f in FILES:
        r = res[f][0]
        out.append(f"  {f}: {r[:300]}")
        if f != "old_vuln.sol":
            out.append(f"     identical to old_vuln? {r == res['old_vuln.sol'][0]}")
txt = "\n".join(out); print(txt)
os.makedirs("results", exist_ok=True); open("results/zhuang_cei.txt", "w").write(txt + "\n")
