# Reviewer 3.2: conditional vs end-to-end representation ceilings.
# A contract without a usable model input (builder error/failure) gets one fixed prediction
# in a deployed pipeline, so all such contracts form one extra equivalence class.
import json
from collections import Counter, defaultdict
rows = [json.loads(l) for l in open("results/ressi_rows.jsonl")]
for ds in ("AGG", "RSD"):
    R = [r for r in rows if r["ds"] == ds]; N = len(R)
    print(f"\n===== {ds}: {N} contracts, labels {dict(Counter(r['label'] for r in R))} =====")
    for key, nm in (("z_sig", "Zhuang family"), ("m_wl", "MANDO path-fixed")):
        S = [r for r in R if r.get(key)]; F = [r for r in R if not r.get(key)]
        cls = defaultdict(Counter)
        for r in S: cls[r[key]][r["label"]] += 1
        best = sum(max(c.values()) for c in cls.values())
        fl = Counter(r["label"] for r in F); fbest = max(fl.values()) if F else 0
        print(f"  {nm}")
        print(f"    usable {len(S)}/{N} ({len(S)/N:.1%}); excluded {len(F)} -> labels {dict(fl)}")
        if S: print(f"    conditional ceiling     = {best}/{len(S)} = {best/len(S):.3f}")
        print(f"    end-to-end (best fixed) = {best + fbest}/{N} = {(best + fbest)/N:.3f}")
        print(f"    end-to-end (strict)     = {best}/{N} = {best/N:.3f}")
