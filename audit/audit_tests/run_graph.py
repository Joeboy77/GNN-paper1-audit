import sys
sys.path.insert(0, "../tools/reentrancy")
from AutoExtractGraph import generate_graph
for f in sys.argv[1:]:
    print("\n=====", f)
    try:
        n, e = generate_graph(f)
        print("NODES:", sorted(n, key=lambda x: x[0]))
        print("EDGES:", sorted(e, key=lambda x: (x[2], x[3])))
    except Exception as ex:
        print("ERROR:", type(ex).__name__, ex)
