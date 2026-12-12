import importlib.util, glob
EXTRACTORS = {
    "GNNSCVulDetector": "GNNSCVulDetector/tools/reentrancy/AutoExtractGraph.py",
    "CGE":              "GPSCVulDetector/graph_extractor_example/GraphExtractor.py",
    "AME":              "AMEVulDetector/graph_generator_example/GraphGenerator.py",
}
TESTS = sorted(glob.glob("GNNSCVulDetector/audit_tests/*.sol"))
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
for name, path in EXTRACTORS.items():
    print("\n##########", name)
    try:
        m = load(name, path)
    except Exception as ex:
        print("LOAD ERROR:", type(ex).__name__, ex); continue
    for t in TESTS:
        f = t.split('/')[-1]
        try:
            n, e = m.generate_graph(t)
            print(f, "| nodes:", len(n), "| edges:", len(e))
            print("   N:", sorted(n, key=lambda x: x[0]))
            print("   E:", sorted(e, key=lambda x: (x[2], x[3])))
        except Exception as ex:
            print(f, "| ERROR:", type(ex).__name__, ex)
