# Reviewer 3.4: summarise GNNSCVulDetector over repeated grouped splits (best-F1 epoch = original protocol, and last epoch).
import re, glob, json, math, os
from statistics import mean, stdev
TCRIT = {1: 12.71, 2: 4.30, 3: 3.18, 4: 2.78, 5: 2.57, 6: 2.45, 7: 2.36, 8: 2.31, 9: 2.26}
def blocks(p):
    return [tuple(map(float, m)) for m in re.findall(r"TP\S*\s*([\d.]+)\s*FN\S*\s*([\d.]+)\s*FP\S*\s*([\d.]+)\s*TN\S*\s*([\d.]+)", open(p, errors="ignore").read())]
def met(tp, fn, fp, tn):
    d = lambda a, b: a / b if b else 0.0
    p, r = d(tp, tp + fp), d(tp, tp + fn); den = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    return dict(acc=d(tp + tn, tp + fn + fp + tn), prec_vul=p, rec_vul=r, f1=d(2 * p * r, p + r), mcc=d(tp * tn - fp * fn, den),
                prec_safe=d(tn, tn + fn), rec_safe=d(tn, tn + fp))
def split(log, nval):
    V = [b for b in blocks(log) if abs(sum(b) - nval) < 0.5]
    if not V: return None
    M = [met(*b) for b in V]; best = max(range(len(M)), key=lambda i: M[i]["f1"])
    pos = V[0][0] + V[0][1]
    return dict(epochs=len(M), best_epoch=best + 1, best=M[best], last=M[-1], clean_acc=1 - pos / nval, f1_curve=[m["f1"] for m in M])
def agg(xs):
    n = len(xs); m = mean(xs); s = stdev(xs) if n > 1 else 0.0; h = TCRIT.get(n - 1, 1.96) * s / math.sqrt(n) if n > 1 else 0.0
    return f"{m:.3f} ± {s:.3f} [95% CI {m - h:.3f}, {m + h:.3f}]"
out = []; R = {}
ref = split("results/gnnscv_grouped_train.log", 1256)
if ref: out.append(f"single split in paper: best F1 {ref['best']['f1']:.3f} (epoch {ref['best_epoch']}), last F1 {ref['last']['f1']:.3f}, last MCC {ref['last']['mcc']:.3f}")
for mode, nm in (("a", "grouped by contract"), ("b", "grouped by contract + identical inputs")):
    S = {}
    for d in sorted(glob.glob(f"GNNSCV_grouped/splits/{mode}*")):
        k = os.path.basename(d); log = f"results/gnnscv_splits/{k}.log"
        if os.path.exists(f"results/gnnscv_splits/{k}.done"):
            r = split(log, len(json.load(open(f"{d}/valid.json"))))
            if r: S[k] = r
    R[mode] = S
    out.append(f"\n== mode {mode} ({nm}): {len(S)} finished splits")
    for k, r in S.items():
        out.append(f"  {k}: best F1 {r['best']['f1']:.3f} @ep{r['best_epoch']} | last: acc {r['last']['acc']:.3f} F1 {r['last']['f1']:.3f} MCC {r['last']['mcc']:.3f} | always-clean acc {r['clean_acc']:.3f}")
    if S:
        for which in ("best", "last"):
            out.append(f"  {which:4s} epoch: " + " | ".join(f"{m} {agg([r[which][m] for r in S.values()])}" for m in ("f1", "mcc")))
            out.append(f"             vul P/R {mean(r[which]['prec_vul'] for r in S.values()):.3f}/{mean(r[which]['rec_vul'] for r in S.values()):.3f}"
                       f" | safe P/R {mean(r[which]['prec_safe'] for r in S.values()):.3f}/{mean(r[which]['rec_safe'] for r in S.values()):.3f}")
txt = "\n".join(out); print(txt); open("results/gnnscv_splits_summary.txt", "w").write(txt + "\n")
try:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 4), sharey=True, facecolor="white")
    for a, mode in zip(ax, ("a", "b")):
        for k, r in R[mode].items(): a.plot(range(1, len(r["f1_curve"]) + 1), r["f1_curve"], lw=1, alpha=0.8)
        if ref: a.axhline(0.846, color="grey", ls="--", lw=1, label="reported (original split) 0.846")
        a.set_title(f"mode {mode}: validation F1 per epoch"); a.set_xlabel("epoch"); a.legend(frameon=False, fontsize=8)
    ax[0].set_ylabel("validation F1"); os.makedirs("results/figs", exist_ok=True)
    fig.savefig("results/figs/gnnscv_splits_valid_f1.png", dpi=150, bbox_inches="tight"); print("plot: results/figs/gnnscv_splits_valid_f1.png")
except ImportError: print("(matplotlib not installed here: plot skipped)")
