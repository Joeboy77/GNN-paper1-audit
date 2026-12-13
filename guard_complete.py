import json, re, csv, glob, collections
V = {json.loads(l)["mutant"]: json.loads(l) for l in open("results/slither_verify.jsonl")}
M = {json.loads(l)["mutant"]: json.loads(l) for l in open("results/mutation_mando.jsonl")}
Z = {x["mutant"]: x for x in csv.DictReader(open("results/mutation_zhuang.csv"))}
valid = lambda k: k in M and M[k]["orig_ok"] and M[k]["mut_ok"]
HDR = re.compile(r'\b(function\s*(\w*)\s*\([^)]*\)|receive\s*\(\s*\)|fallback\s*\([^)]*\))[^{;]*?\b(nonReentrant|noReentrancy)\b', re.S)
def guarded(path):
    s = re.sub(r'//[^\n]*', '', open(path, encoding="utf-8", errors="ignore").read())
    s = re.sub(r'/\*.*?\*/', '', s, flags=re.S)
    out = set()
    for m in HDR.finditer(s):
        h = m.group(1)
        out.add("receive" if h.startswith("receive") else "fallback" if h.startswith("fallback") else (m.group(2) or "fallback"))
    return out
L = []
for t in ("guardNR", "guardNoR"):
    c = collections.Counter(); zc = collections.Counter(); mc = collections.Counter()
    for k, v in V.items():
        if v["type"] != t or not valid(k) or v["status"] in ("slither_error", "orig_not_flagged"): continue
        flagged = set(v["o"]["funcs"]); g = guarded(k)
        complete = flagged <= g
        c["complete" if complete else "incomplete"] += 1
        if complete:
            mc["n"] += 1; mc["unch"] += (M[k].get("unchanged") is True)
            z = Z.get(k)
            if z and z["orig_usable"] == "True":
                zc["n"] += 1; zc["unch"] += (z["unchanged"] == "True")
    L.append("%-9s %s | on COMPLETE guards: Zhuang unchanged %d/%d, MANDO unchanged %d/%d" % (
        t, dict(c), zc["unch"], zc["n"], mc["unch"], mc["n"]))
L.append("")
for lab in ("reentrant", "safe"):
    fs = glob.glob("ressi/benchmarks/aggregated-benchmark/src/%s/*.sol" % lab)
    inj = sum("injected REENTRANCY" in open(f, encoding="utf-8", errors="ignore").read() for f in fs)
    L.append("AGG %-9s %3d files, %3d contain '//injected REENTRANCY'" % (lab, len(fs), inj))
fs = glob.glob("ressi/benchmarks/aggregated-benchmark/src/reentrant/*.sol")
v1 = sum(bool(re.search(r'\.call\.value\(\s*1\s*\)\(\s*""\s*\)', open(f, encoding="utf-8", errors="ignore").read())) for f in fs)
L.append("AGG reentrant files containing call.value(1)(\"\"): %d" % v1)
txt = "\n".join(L); print(txt); open("results/guard_complete.txt", "w").write(txt + "\n")
