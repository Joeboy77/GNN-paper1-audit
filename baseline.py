import re, glob, os
def strip(s): return re.sub(r"//.*|/\*[\s\S]*?\*/", "", s)
def load():
    D = []
    for f in glob.glob("ressi/benchmarks/RSD/src/*.sol"):
        D.append(("RSD", 1 if "_ree" in os.path.basename(f) else 0, strip(open(f, errors="ignore").read())))
    for lab, sub in ((1, "reentrant"), (0, "safe")):
        for f in glob.glob(f"ressi/benchmarks/aggregated-benchmark/src/{sub}/*.sol"):
            D.append(("AGG", lab, strip(open(f, errors="ignore").read())))
    for f in glob.glob("smartbugs-curated/dataset/*/*.sol"):
        D.append(("SBC", 1 if "/reentrancy/" in f else 0, strip(open(f, errors="ignore").read())))
    return D
RULES = {
  "has .call.value (old syntax)":     r"\.call\.value\s*\(",
  "has value-call (old or new)":      r"\.call\s*(\.value\s*\(|\{\s*value)",
  "has any external call/send/xfer":  r"\.(call|delegatecall|send|transfer)\s*[\(\{\.]",
  "always 'reentrant'":               r"",
}
def m(y, p):
    tp = sum(a and b for a, b in zip(y, p)); tn = sum((not a) and (not b) for a, b in zip(y, p))
    fp = sum((not a) and b for a, b in zip(y, p)); fn = sum(a and (not b) for a, b in zip(y, p))
    acc = (tp + tn) / len(y); pr = tp / (tp + fp) if tp + fp else 0; rc = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * pr * rc / (pr + rc) if pr + rc else 0
    den = ((tp+fp)*(tp+fn)*(tn+fp)*(tn+fn)) ** 0.5; mcc = (tp*tn - fp*fn) / den if den else 0
    return f"acc {acc:.3f}  prec {pr:.3f}  rec {rc:.3f}  F1 {f1:.3f}  MCC {mcc:.3f}"
D = load()
for ds in ("SBC", "AGG", "RSD"):
    S = [d for d in D if d[0] == ds]
    print(f"\n== {ds}: {len(S)} contracts, {sum(d[1] for d in S)} reentrant")
    y = [d[1] for d in S]
    for name, rx in RULES.items():
        p = [1 if rx == "" else int(bool(re.search(rx, d[2]))) for d in S]
        print(f"  {name:34s} {m(y, p)}")
