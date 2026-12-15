import sys, types, importlib.util, json, csv, re, collections
sys.modules["torch"] = types.ModuleType("torch")                      # patterns do not need torch
pk = types.ModuleType("pattern_extractor_example"); ml = types.ModuleType("pattern_extractor_example.MLP_layer")
ml.MLP = object; sys.modules["pattern_extractor_example"] = pk; sys.modules["pattern_extractor_example.MLP_layer"] = ml
def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
CGE = load("cge", "GPSCVulDetector/pattern_extractor_example/PatternExtract_RE.py")
AME = load("ame", "AMEVulDetector/pattern_extractor_example/PatternExtract_RE.py")
def pat(m, f):
    try: return tuple(m.extract_pattern(f))
    except Exception as e: return ("ERR", type(e).__name__)
L = ["== Controlled contracts: (callValueInvocation, balanceDeduction, enoughBalance) =="]
for f in ["old_vuln", "old_guard_noReentrancy", "old_guard_nonReentrant", "old_fixed_cei", "old_nocall", "new_vuln",
          "v06_function", "v06_fallback", "v06_receive"]:
    p = "audit/audit_tests/%s.sol" % f
    L.append("%-24s CGE %-14s AME %s" % (f, pat(CGE, p), pat(AME, p)))
V = {json.loads(l)["mutant"]: json.loads(l) for l in open("results/slither_verify.jsonl")}
M = {json.loads(l)["mutant"]: json.loads(l) for l in open("results/mutation_mando.jsonl")}
Z = {x["mutant"]: x for x in csv.DictReader(open("results/mutation_zhuang.csv"))}
HDR = re.compile(r'\b(function\s*(\w*)\s*\([^)]*\)|receive\s*\(\s*\)|fallback\s*\([^)]*\))[^{;]*?\b(nonReentrant|noReentrancy)\b', re.S)
def guarded(path):
    s = re.sub(r'//[^\n]*', '', open(path, encoding="utf-8", errors="ignore").read()); s = re.sub(r'/\*.*?\*/', '', s, flags=re.S)
    return {("receive" if m.group(1).startswith("receive") else "fallback" if m.group(1).startswith("fallback") else (m.group(2) or "fallback")) for m in HDR.finditer(s)}
valid = lambda k: k in M and M[k]["orig_ok"] and M[k]["mut_ok"]
sets = {
  "guardNR (complete)":  [k for k, v in V.items() if v["type"] == "guardNR" and valid(k) and v["status"] not in ("slither_error", "orig_not_flagged") and set(v["o"]["funcs"]) <= guarded(k)],
  "guardNoR (complete)": [k for k, v in V.items() if v["type"] == "guardNoR" and valid(k) and v["status"] not in ("slither_error", "orig_not_flagged") and set(v["o"]["funcs"]) <= guarded(k)],
  "cei (verified)":      [k for k, v in V.items() if v["type"] == "cei" and v["status"] == "verified" and valid(k)],
}
L.append(""); L.append("== Generated fixes: does the FULL CGE/AME input (graph + patterns) stay the same? ==")
for name, ks in sets.items():
    c = collections.Counter()
    for k in ks:
        z = Z.get(k)
        if not z or z["orig_usable"] != "True": continue
        o = M[k]["orig"]; c["n"] += 1
        pu = pat(CGE, o) == pat(CGE, k); gu = z["unchanged"] == "True"
        c["patterns_unchanged"] += pu; c["graph_unchanged"] += gu; c["full_input_unchanged"] += (pu and gu)
        c["cge_ame_agree"] += (pat(CGE, k) == pat(AME, k))
    L.append("%-20s n=%3d | graph unchanged %3d | patterns unchanged %3d | FULL input unchanged %3d | CGE==AME patterns %3d" % (
        name, c["n"], c["graph_unchanged"], c["patterns_unchanged"], c["full_input_unchanged"], c["cge_ame_agree"]))
txt = "\n".join(L); print(txt); open("results/cge_patterns.txt", "w").write(txt + "\n")
