import json, os, sys, urllib.request
VERS = sys.argv[1:] or ["0.4.24", "0.4.25", "0.8.0"]
BASE = "https://binaries.soliditylang.org/linux-amd64/"
HDR = {"User-Agent": "Mozilla/5.0"}
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=HDR)).read()
releases = json.loads(get(BASE + "list.json"))["releases"]
d = os.path.expanduser("~/.solc-select/artifacts"); os.makedirs(d, exist_ok=True)
for v in VERS:
    out = os.path.join(d, "solc-" + v)
    if os.path.exists(out): print("have", v); continue
    if v not in releases: print("NOT AVAILABLE", v); continue
    open(out, "wb").write(get(BASE + releases[v])); os.chmod(out, 0o755)
    print("installed", v)
