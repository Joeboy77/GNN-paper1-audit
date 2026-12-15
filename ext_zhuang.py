import importlib.util, io, contextlib
spec = importlib.util.spec_from_file_location("z", "GNNSCVulDetector/tools/reentrancy/AutoExtractGraph.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
def g(p):
    with contextlib.redirect_stdout(io.StringIO()):
        try: return m.generate_graph(p)
        except Exception as e: return ("ERR", repr(e))
D = "audit/audit_tests/extended/"
for k in ("inh", "cross", "multi", "internal", "nested"):
    a, b = g(D + k + "_vuln.sol"), g(D + k + "_fixed.sol")
    sz = lambda x: "ERR" if x[0] == "ERR" else "%d nodes/%d edges" % (len(x[0]), len(x[1]))
    print("%-9s vuln %-18s fixed %-18s identical=%s" % (k, sz(a), sz(b), repr(a) == repr(b)))
