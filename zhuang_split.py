import importlib.util, io, contextlib
spec = importlib.util.spec_from_file_location("z", "GNNSCVulDetector/tools/reentrancy/AutoExtractGraph.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
out = []
for f in ["v06_function.sol", "v06_fallback.sol", "v06_receive.sol"]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try: n, e = m.generate_graph("audit/audit_tests/" + f); r = "%d nodes, %d edges" % (len(n), len(e))
        except Exception as ex: r = "ERROR " + repr(ex)
    out.append("%-18s %s" % (f, r))
txt = "\n".join(out); print(txt); open("results/zhuang_split.txt", "w").write(txt + "\n")
