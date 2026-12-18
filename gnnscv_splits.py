# Reviewer 3.4: repeated contract-level splits for GNNSCVulDetector.
# (a) group = contract; (b) group = contract, merged with any contract sharing an identical record (union-find).
import json, os, random
from collections import Counter, defaultdict
D = json.load(open("GNNSCV_grouped/train_data/reentrancy/train.json")) + json.load(open("GNNSCV_grouped/train_data/reentrancy/valid.json"))
key = lambda r: json.dumps([r["graph"], r["node_features"]])
names = sorted({r["contract_name"] for r in D})
par = {c: c for c in names}
def find(c):
    while par[c] != c: par[c] = par[par[c]]; c = par[c]
    return c
first = {}
for r in D:
    k = key(r)
    if k in first: par[find(r["contract_name"])] = find(first[k])
    else: first[k] = r["contract_name"]
print(f"{len(D)} records, {len(names)} contracts, {sum(int(r['targets']) for r in D)} vulnerable records")
for mode in ("a", "b"):
    grp = {c: (c if mode == "a" else find(c)) for c in names}
    size = Counter(grp[r["contract_name"]] for r in D)
    print(f"\n== mode {mode}: {len(size)} groups; largest group = {max(size.values())} records ({max(size.values())/len(D):.1%})")
    for seed in range(10):
        gs = sorted(size); random.Random(seed).shuffle(gs); val, n = set(), 0
        for g in gs:
            if n >= 0.2 * len(D): break
            if n + size[g] <= 0.3 * len(D): val.add(g); n += size[g]
        tr = [r for r in D if grp[r["contract_name"]] not in val]; va = [r for r in D if grp[r["contract_name"]] in val]
        seen = {key(r) for r in tr}; ov = sum(key(r) in seen for r in va) / max(len(va), 1)
        d = f"GNNSCV_grouped/splits/{mode}{seed}"; os.makedirs(d, exist_ok=True)
        json.dump(tr, open(f"{d}/train.json", "w")); json.dump(va, open(f"{d}/valid.json", "w"))
        print(f"  split {mode}{seed}: train {len(tr)} rec / valid {len(va)} rec, {len({r['contract_name'] for r in va})} contracts, "
              f"{sum(int(r['targets']) for r in va)} vulnerable ({sum(int(r['targets']) for r in va)/len(va):.1%}), valid inputs seen in train {ov:.1%}")
