import json, collections, hashlib, random
import numpy as np, networkx as nx
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import matthews_corrcoef, f1_score, accuracy_score
rows = [json.loads(l) for l in open("results/ressi_rows.jsonl")]
rows = [r for r in rows if r["ds"] == "AGG" and r.get("m_outcome") == "graph"]
G = [nx.read_gpickle("results/graphs_typed/AGG/%s.gpickle" % r["name"]) for r in rows]
y = np.array([r["label"] for r in rows]); grp = np.array([r["m_wl"] for r in rows])
md5 = lambda s: hashlib.md5(s.encode()).hexdigest()[:12]
def wl(g, h=3):
    lab = {n: g.nodes[n]["t"] for n in g}; f = collections.Counter("0:" + l for l in lab.values())
    for it in range(1, h + 1):
        new = {}
        for n in g:
            o = sorted(g.edges[n, v]["e"] + ">" + lab[v] for v in g.successors(n))
            i = sorted(g.edges[u, n]["e"] + "<" + lab[u] for u in g.predecessors(n))
            new[n] = md5(lab[n] + "|" + ",".join(o) + "|" + ",".join(i))
        lab = new; f.update("%d:%s" % (it, l) for l in lab.values())
    return dict(f)
X = DictVectorizer().fit_transform([wl(g) for g in G])
print("graphs:", len(rows), "reentrant:", int(y.sum()), "groups:", len(set(grp)))
MODELS = [("LogReg", lambda: LogisticRegression(max_iter=5000)),
          ("RandForest", lambda: RandomForestClassifier(n_estimators=300, random_state=0))]
def group_folds(idx, seed, k=5):
    gs = sorted(set(grp[idx])); random.Random(seed).shuffle(gs); fold = {g: i % k for i, g in enumerate(gs)}
    return [(idx[[fold[grp[j]] != f for j in idx]], idx[[fold[grp[j]] == f for j in idx]]) for f in range(k)]
def strat_folds(idx, seed, k=5):
    return [(idx[a], idx[b]) for a, b in StratifiedKFold(k, shuffle=True, random_state=seed).split(idx, y[idx])]
def run(name, idx, folder):
    out = []
    for mn, mk in MODELS:
        sc = []; twins = []
        for seed in range(5):
            pred = np.zeros(len(y), dtype=int); seen = []
            for tr, te in folder(idx, seed):
                pred[te] = mk().fit(X[tr], y[tr]).predict(X[te])
                trg = set(grp[tr]); twins += [grp[j] in trg for j in te]
            sc.append((accuracy_score(y[idx], pred[idx]), f1_score(y[idx], pred[idx]), matthews_corrcoef(y[idx], pred[idx])))
        a = np.array(sc); out.append("%-22s %-10s n=%3d  acc %.3f±%.3f  F1 %.3f±%.3f  MCC %.3f±%.3f  test-with-twin-in-train %.0f%%" % (
            name, mn, len(idx), a[:, 0].mean(), a[:, 0].std(), a[:, 1].mean(), a[:, 1].std(), a[:, 2].mean(), a[:, 2].std(), 100 * np.mean(twins)))
    return out
allidx = np.arange(len(y))
first = {}; [first.setdefault(g, i) for i, g in enumerate(grp)]
dedup = np.array(sorted(first.values()))
L = run("1 random split", allidx, strat_folds) + run("2 group split", allidx, group_folds) + run("3 dedup + random", dedup, strat_folds)
txt = "\n".join(L); print(txt); open("results/split_leakage.txt", "w").write(txt + "\n")
