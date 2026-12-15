import json, glob, statistics as st, collections, networkx as nx
rows = [json.loads(l) for l in open("results/ressi_rows.jsonl")]
med = lambda a: "%.0f" % st.median(a) if a else "-"
print("dataset label  n | Zhuang graphs: median nodes/edges | MANDO graphs: median nodes/edges")
for ds in ("AGG", "RSD"):
    for lab in (1, 0):
        R = [r for r in rows if r["ds"] == ds and r["label"] == lab]
        Zg = [r for r in R if r.get("z_outcome") == "graph"]; Mg = [r for r in R if r.get("m_outcome") == "graph"]
        print("%-4s %-6s %3d | %3d graphs  %s / %s | %3d graphs  %s / %s" % (ds, "ree" if lab else "safe", len(R),
              len(Zg), med([r["z_nodes"] for r in Zg]), med([r["z_edges"] for r in Zg]),
              len(Mg), med([r["m_nodes"] for r in Mg]), med([r["m_edges"] for r in Mg])))
nt, et = collections.Counter(), collections.Counter()
for f in glob.glob("results/graphs_typed/AGG/*.gpickle"):
    g = nx.read_gpickle(f); nt.update(d["t"] for _, d in g.nodes(data=True)); et.update(d["e"] for _, _, d in g.edges(data=True))
print("\nMANDO node types used across AGG (type -> count):"); [print("  %-28s %d" % kv) for kv in nt.most_common()]
print("MANDO edge types:"); [print("  %-28s %d" % kv) for kv in et.most_common()]
