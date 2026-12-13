import os, json, subprocess, random, difflib, csv, importlib.util, collections
spec = importlib.util.spec_from_file_location("mcfg", "audit/cfg_generator_fixed.py")
mcfg = importlib.util.module_from_spec(spec); spec.loader.exec_module(mcfg)
ART = "/root/.solc-select/artifacts"

def slither(f):
    v = mcfg.get_solc_version(f); p = "%s/solc-%s" % (ART, v)
    if not os.path.exists(p): return {"ok": False, "err": "no solc %s" % v}
    out = "/tmp/sl.json"
    if os.path.exists(out): os.remove(out)
    try:
        r = subprocess.run(["slither", f, "--solc", p, "--detect", "reentrancy-eth,reentrancy-no-eth", "--json", out],
                           capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired: return {"ok": False, "err": "timeout"}
    if not os.path.exists(out): return {"ok": False, "err": (r.stderr or r.stdout)[-200:]}
    j = json.load(open(out))
    if not j.get("success"): return {"ok": False, "err": str(j.get("error"))[:200]}
    dets = j.get("results", {}).get("detectors", [])
    funcs = sorted({e.get("name") for d in dets for e in d.get("elements", []) if e.get("type") == "function"})
    return {"ok": True, "n": len(dets), "funcs": funcs}

rows = [json.loads(l) for l in open("mutants/manifest.jsonl")]
OUT = "results/slither_verify.jsonl"; done = set()
if os.path.exists(OUT):
    for l in open(OUT): done.add(json.loads(l)["mutant"])
cache = {}
for i, r in enumerate(rows):
    if r["mutant"] in done: continue
    if r["orig"] not in cache: cache[r["orig"]] = slither(r["orig"])
    o, m = cache[r["orig"]], slither(r["mutant"])
    if not (o["ok"] and m["ok"]): st = "slither_error"
    elif o["n"] == 0: st = "orig_not_flagged"
    elif m["n"] == 0: st = "verified"
    elif m["n"] < o["n"]: st = "partial"
    else: st = "still_flagged"
    rec = dict(r, status=st, o=o, m=m)
    with open(OUT, "a") as fh: fh.write(json.dumps(rec) + "\n")
    print("[%d/%d] %s %s %s -> %s" % (i + 1, len(rows), r["ds"], r["type"], os.path.basename(r["mutant"]), st), flush=True)

# ---------- summary ----------
V = {json.loads(l)["mutant"]: json.loads(l) for l in open(OUT)}
M = {json.loads(l)["mutant"]: json.loads(l) for l in open("results/mutation_mando.jsonl")}
Z = {x["mutant"]: x for x in csv.DictReader(open("results/mutation_zhuang.csv"))}
valid = lambda k: k in M and M[k]["orig_ok"] and M[k]["mut_ok"]
L = ["== Slither status of compile-valid fixes (by dataset and type) =="]
S = collections.defaultdict(collections.Counter)
for k, v in V.items():
    if valid(k): S[(v["ds"], v["type"])][v["status"]] += 1
for key in sorted(S): L.append("%-4s %-9s %s" % (key[0], key[1], dict(S[key])))
L.append("")
L.append("== RQ3 re-scored on Slither-VERIFIED fixes only ==")
for t in ("cei", "guardNR", "guardNoR"):
    ks = [k for k, v in V.items() if v["type"] == t and v["status"] == "verified" and valid(k)]
    mu = sum(M[k].get("unchanged") is True for k in ks)
    zk = [k for k in ks if k in Z and Z[k]["orig_usable"] == "True"]
    zu = sum(Z[k]["unchanged"] == "True" for k in zk)
    L.append("%-9s verified=%3d | MANDO unchanged %d/%d | Zhuang unchanged %d/%d" % (t, len(ks), mu, len(ks), zu, len(zk)))
txt = "\n".join(L); print(txt); open("results/slither_verify_summary.txt", "w").write(txt + "\n")

# ---------- manual review files ----------
def diff(a, b):
    A = open(a, encoding="utf-8", errors="ignore").read().splitlines()
    B = open(b, encoding="utf-8", errors="ignore").read().splitlines()
    return "\n".join(difflib.unified_diff(A, B, "original", "fixed", n=4, lineterm=""))
def dump(keys, path, title):
    with open(path, "w") as fh:
        fh.write(title + "\n\n")
        for n, k in enumerate(keys, 1):
            v = V.get(k, {}); z = Z.get(k, {})
            fh.write("#### %d. %s | slither=%s | MANDO unchanged=%s | Zhuang unchanged=%s\n" % (
                n, k, v.get("status"), M[k].get("unchanged"), z.get("unchanged")))
            fh.write("slither original flags: %s | fixed flags: %s\n" % (v.get("o", {}).get("funcs"), v.get("m", {}).get("funcs")))
            fh.write(diff(M[k]["orig"], k) + "\n\n")
random.seed(1)
cei = [k for k in M if M[k]["type"] == "cei" and valid(k)]
miss = [k for k in cei if M[k].get("unchanged") is True]
rest = random.sample([k for k in cei if k not in miss], min(10, len(cei) - len(miss)))
dump(miss + rest, "results/manual_cei_review.txt", "CEI fixes: all MANDO-unchanged cases, then 10 random others")
gd = random.sample([k for k in M if M[k]["type"] == "guardNR" and valid(k)], 10)
dump(gd, "results/manual_guard_review.txt", "Guard fixes (nonReentrant): 10 random cases")
print("review files written:", len(miss) + len(rest), "CEI,", len(gd), "guard")
