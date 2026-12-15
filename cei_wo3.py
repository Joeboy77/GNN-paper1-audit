import sys, types, importlib.util, json, csv
sys.modules["torch"] = types.ModuleType("torch")
pk = types.ModuleType("pattern_extractor_example"); ml = types.ModuleType("pattern_extractor_example.MLP_layer"); ml.MLP = object
sys.modules["pattern_extractor_example"] = pk; sys.modules["pattern_extractor_example.MLP_layer"] = ml
s = importlib.util.spec_from_file_location("cge", "GPSCVulDetector/pattern_extractor_example/PatternExtract_RE.py"); C = importlib.util.module_from_spec(s); s.loader.exec_module(C)
pat = lambda f: tuple(C.extract_pattern(f))
V = {json.loads(l)["mutant"]: json.loads(l) for l in open("results/slither_verify.jsonl")}
M = {json.loads(l)["mutant"]: json.loads(l) for l in open("results/mutation_mando.jsonl")}
Z = {x["mutant"]: x for x in csv.DictReader(open("results/mutation_zhuang.csv"))}
BEH = ("0x1ae8eac5045cd436e5f8ca78fee20323f4050c95", "0x2a98d8fc14b31b346ff6c56dc2a252c434f628f2", "0xb7c5c5aa4d42967efe906e1b66cb8df9cebf04f7")
ks = [k for k, v in V.items() if v["type"] == "cei" and v["status"] == "verified" and k in M and M[k]["orig_ok"] and M[k]["mut_ok"]]
for label, sel in (("all verified", ks), ("without the 3 behaviour-changing", [k for k in ks if not any(b in k for b in BEH)])):
    mu = sum(M[k].get("unchanged") is True for k in sel)
    zk = [k for k in sel if k in Z and Z[k]["orig_usable"] == "True"]
    zg = sum(Z[k]["unchanged"] == "True" for k in zk)
    zf = sum(Z[k]["unchanged"] == "True" and pat(M[k]["orig"]) == pat(k) for k in zk)
    print("%-34s MANDO %d/%d | Zhuang graph %d/%d | CGE/AME full input %d/%d" % (label, mu, len(sel), zg, len(zk), zf, len(zk)))
