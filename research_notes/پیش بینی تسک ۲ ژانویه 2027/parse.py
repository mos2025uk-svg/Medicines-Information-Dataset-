import sys, re, json
src = sys.argv[1]
MONTHS = {"janvier":1,"fevrier":2,"mars":3,"avril":4,"mai":5,"juin":6,"juillet":7,"aout":8,"septembre":9,"octobre":10,"novembre":11,"decembre":12}
lines = open(src, encoding="utf-8-sig").read().split("\n")
subs = []; cur = None; mode = None
for ln in lines:
    m = re.match(r"\s*#(\d+)\s*\|\s*Frequency:\s*(\d+)\s*\|\s*Months:\s*(.*)$", ln)
    if m:
        cur = {"id": int(m.group(1)), "freq": int(m.group(2)), "months": []}
        for tok in m.group(3).split("|"):
            tok = tok.strip()
            if not tok: continue
            name, yr = tok.split()
            cur["months"].append(int(yr)*12 + MONTHS[name] - 1)
        cur["months"] = sorted(set(cur["months"]))
        subs.append(cur); mode = None; continue
    s = ln.strip()
    if s.startswith("Sujet (FR)"): mode = "fr"; continue
    if s.startswith("ترجمه فارسی"): mode = "fa"; continue
    if cur and s and not s.startswith("─") and not s.startswith("=") and mode in ("fr","fa"):
        cur[mode] = (cur.get(mode, "") + " " + s).strip()
json.dump(subs, open("subjects.json","w",encoding="utf-8"), ensure_ascii=False, indent=0)
print(len(subs), "subjects; missing fr:", sum('fr' not in s for s in subs), "missing fa:", sum('fa' not in s for s in subs))
