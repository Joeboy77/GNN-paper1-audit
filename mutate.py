import re, glob, os, json
CALL = re.compile(r'\.call\s*(\.gas\s*\([^)]*\)\s*)?\.value\s*\(|\.call\s*\{[^}]*\bvalue\s*:')
FUNC = re.compile(r'\b(function\b[^{;]*|receive\s*\(\s*\)[^{;]*|fallback\s*\([^)]*\)[^{;]*)\{')
CONTRACT = re.compile(r'\bcontract\s+\w+[^{;]*\{')
ASSIGN = re.compile(r'^\s*([A-Za-z_]\w*)((\s*\[[^\]]*\])|(\.\w+))*\s*(\+=|-=|=)(?!=)[^;]*;\s*$')
SVAR = re.compile(r'^\s*(mapping\s*\(.*\)|uint\d*|int\d*|bool|address(\s+payable)?|bytes\d*|string|[A-Z]\w*)(\[\d*\])*\s+((public|private|internal|constant|immutable)\s+)*(?P<n>[A-Za-z_]\w*)\s*(=[^;]*)?;', re.M)

def body_end(s, i):
    d = 0
    for k in range(i, len(s)):
        if s[k] == '{': d += 1
        elif s[k] == '}':
            d -= 1
            if d == 0: return k
    return None

def funcs(s):
    out = []
    for m in FUNC.finditer(s):
        ob = m.end() - 1; cb = body_end(s, ob)
        if cb is not None: out.append((m.start(), ob, cb))
    return out

def guard(s, mod):
    fs = [f for f in funcs(s) if CALL.search(s[f[1]:f[2]])]
    cons = [m.end() - 1 for m in CONTRACT.finditer(s)]
    edits, owners = [], set()
    for st, ob, cb in fs:
        r = re.search(r'\breturns\b', s[st:ob])
        edits.append((st + r.start() if r else ob, ' %s ' % mod))
        own = [c for c in cons if c < st]
        if own: owners.add(own[-1])
    if not fs or not owners: return None
    for ob in owners:
        edits.append((ob + 1, '\n    bool private _lck_;\n    modifier %s() { require(!_lck_); _lck_ = true; _; _lck_ = false; }\n' % mod))
    for pos, t in sorted(edits, reverse=True): s = s[:pos] + t + s[pos:]
    return s

def state_vars(s, fs):
    t = list(s)
    for st, ob, cb in fs:
        for k in range(ob + 1, cb):
            if s[k] != '\n': t[k] = ' '
    return {m.group('n') for m in SVAR.finditer(''.join(t))}

def cei(s):
    fs = funcs(s); sv = state_vars(s, fs)
    for st, ob, cb in fs:
        lines = s[ob + 1:cb].split('\n')
        ci = next((i for i, l in enumerate(lines) if CALL.search(l)), None)
        if ci is None: continue
        for j in range(ci + 1, len(lines)):
            m = ASSIGN.match(lines[j])
            if m and m.group(1) in sv:
                ind = re.match(r'\s*', lines[ci]).group(0)
                new = lines[:ci] + [ind + lines[j].strip()] + lines[ci:j] + lines[j + 1:]
                return s[:ob + 1] + '\n'.join(new) + s[cb:]
    return None

SETS = {"SBC": sorted(glob.glob("smartbugs-curated/**/reentrancy/*.sol", recursive=True)),
        "AGG": sorted(glob.glob("ressi/**/src/reentrant/*.sol", recursive=True))}
man = open("mutants/manifest.jsonl", "w") if os.makedirs("mutants", exist_ok=True) is None else None
for ds, files in SETS.items():
    print(ds, len(files), "contracts; dirs:", sorted({os.path.dirname(f) for f in files}))
    cnt = {"guardNR": 0, "guardNoR": 0, "cei": 0}
    for f in files:
        s = open(f, encoding="utf-8", errors="ignore").read()
        muts = {"guardNR": guard(s, "nonReentrant"), "guardNoR": guard(s, "noReentrancy"), "cei": cei(s)}
        for typ, ms in muts.items():
            if ms is None: continue
            d = "mutants/%s/%s" % (ds, typ); os.makedirs(d, exist_ok=True)
            p = os.path.join(d, os.path.basename(f)); open(p, "w").write(ms)
            man.write(json.dumps({"ds": ds, "type": typ, "orig": f, "mutant": p}) + "\n"); cnt[typ] += 1
    print("  mutants made:", cnt)
man.close()
