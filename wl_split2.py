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

from sklearn.metrics import recall_score
import collections as C
gs = C.Counter(grp); sizes = C.Counter(gs.values())
pure = sum(1 for g in gs if len(set(y[grp == g])) == 1)
print("structural groups:", len(gs), "| singletons:", sizes[1], "| groups of size>=2:", sum(v for k, v in sizes.items() if k > 1),
      "| contracts in groups>=2:", sum(n for n in gs.values() if n > 1), "| label-pure groups:", pure)
print("groups >=2 by label: reentrant", sum(1 for g, n in gs.items() if n > 1 and y[grp == g][0] == 1),
      "safe", sum(1 for g, n in gs.items() if n > 1 and y[grp == g][0] == 0))
def run(name, idx, folder):
    out = []
    for mn, mk in MODELS:
        sc = []
        for seed in range(10):
            pred = np.zeros(len(y), dtype=int)
            for tr, te in folder(idx, seed): pred[te] = mk().fit(X[tr], y[tr]).predict(X[te])
            yt, yp = y[idx], pred[idx]
            sc.append((matthews_corrcoef(yt, yp), f1_score(yt, yp), recall_score(yt, yp), recall_score(1 - yt, 1 - yp)))
        a = np.array(sc); m = a.mean(0); sd = a.std(0, ddof=1); ci = 2.262 * sd / np.sqrt(len(a))
        out.append((name, mn, a))
        print("%-22s %-10s n=%3d  MCC %.3f+-%.3f [95%% CI %.3f-%.3f]  F1 %.3f+-%.3f  recall(reentrant) %.3f+-%.3f  recall(safe) %.3f+-%.3f" % (
            name, mn, len(idx), m[0], sd[0], m[0] - ci[0], m[0] + ci[0], m[1], sd[1], m[2], sd[2], m[3], sd[3]))
    return out
allidx = np.arange(len(y)); first = {}
for i, g in enumerate(grp): first.setdefault(g, i)
dedup = np.array(sorted(first.values()))
R = run("1 random", allidx, strat_folds) + run("2 group", allidx, group_folds) + run("3 dedup random", dedup, strat_folds)
from scipy.stats import wilcoxon
d = {(n, m): a for n, m, a in R}
for mn in ("LogReg", "RandForest"):
    for x1, x2, what in (("1 random", "2 group", "leakage (same 427 contracts)"), ("2 group", "3 dedup random", "composition (no twins in either)")):
        p = wilcoxon(d[(x1, mn)][:, 0], d[(x2, mn)][:, 0]).pvalue
        print("%-10s %-32s MCC %.3f -> %.3f  diff %.3f  Wilcoxon p=%.4f" % (mn, what, d[(x1, mn)][:, 0].mean(), d[(x2, mn)][:, 0].mean(),
              d[(x1, mn)][:, 0].mean() - d[(x2, mn)][:, 0].mean(), p))
