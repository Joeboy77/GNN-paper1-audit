import os, subprocess, json, importlib.util, sys
sys.argv = ["x"]
src = open("mando_mut.py").read().split("rows = [json.loads")[0]   # reuse load/typed/same from mando_mut.py
exec(src)
ART = "/root/.solc-select/artifacts"
def slither_n(f):
    v = mcfg.get_solc_version(f); out = "/tmp/sl.json"
    if os.path.exists(out): os.remove(out)
    subprocess.run(["slither", f, "--solc", "%s/solc-%s" % (ART, v), "--detect", "reentrancy-eth,reentrancy-no-eth", "--json", out],
                   capture_output=True, text=True, timeout=180)
    if not os.path.exists(out): return "err"
    j = json.load(open(out)); return len(j.get("results", {}).get("detectors", [])) if j.get("success") else "err"
D = "audit/audit_tests/extended/"
for k in ("inh", "cross", "multi", "internal", "nested"):
    a, ea = typed(D + k + "_vuln.sol", "a"); b, eb = typed(D + k + "_fixed.sol", "b")
    sv, sf = slither_n(D + k + "_vuln.sol"), slither_n(D + k + "_fixed.sol")
    res = "n/a (%s)" % (ea or eb) if a is None or b is None else ("IDENTICAL" if same(a, b) is True else "changed")
    print("%-9s slither vuln=%s fixed=%s | MANDO %s" % (k, sv, sf, res))
