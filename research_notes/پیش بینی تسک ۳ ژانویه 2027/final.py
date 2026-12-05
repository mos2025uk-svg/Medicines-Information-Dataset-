import json, numpy as np, collections
exec(open("model.py").read().split("# --- rolling-origin backtest ---")[0])
W = dict(a=1.0, b=4.0, c=1.0, d=0.5)   # n_all + 4*decay(half-life 8m) + 1*same-calendar-month count + 0.5*analog
def score(r): return W["a"]*r["n_all"] + W["b"]*r["decay8"] + W["c"]*r["same_cal_month_n"] + W["d"]*r["analog"]
# empirical hit rate by rank bucket over full months Jul24..Nov26
BT = [t for t in ALL if 2024*12+6 <= t <= 2026*12+10]
buckets = [(1,10),(11,20),(21,30),(31,40),(41,60)]
hits = collections.defaultdict(list); jan = collections.defaultdict(list)
p_at = {10: [], 20: [], 30: []}
for T in BT:
    rows, ys, ids = build(T)
    sc = np.array([score(r) for r in rows]); order = np.argsort(-sc)
    for lo, hi in buckets:
        sel = order[lo-1:hi]; hits[(lo,hi)].append(np.mean([ys[i] for i in sel]))
        if T % 12 == 0: jan[(lo,hi)].append(np.mean([ys[i] for i in sel]))
    for k in p_at: p_at[k].append(np.mean([ys[i] for i in order[:k]]))
rand = np.mean([len(sets[T] - {s for s in sets[T] if first[s] == T}) / len(build(T)[1]) for T in BT])
calib = {b: float(np.mean(v)) for b, v in hits.items()}
print("Empirical hit rate by rank (Jul24–Nov26, 29 months):", {f"{a}-{b}": round(v,2) for (a,b), v in calib.items()}, "random≈", round(rand,2))
print("January months only:", {f"{a}-{b}": [round(x,2) for x in v] for (a,b), v in jan.items()})
print("P@10/20/30:", {k: round(float(np.mean(v)),3) for k, v in p_at.items()})
# --- predict January 2027 ---
T = 2027*12
rows, ys, ids = build(T)
an = analog_sets(T)
print("Analog months for Dec 2026 -> successors used:", [round(v,2) for v, _ in an])
sc = np.array([score(r) for r in rows]); order = np.argsort(-sc)
byid = {x["id"]: x for x in S}
out = []
for rank, i in enumerate(order[:60], 1):
    sid = ids[i]; r = rows[i]; x = byid[sid]
    b = next(b for b in buckets if b[0] <= rank <= b[1])
    out.append({"rank": rank, "id": sid, "score": round(float(sc[i]), 2), "hit_rate": round(calib[b], 2),
                "n_months": r["n_all"], "last_seen": lab(max(x["months"])), "in_dec26": int(2026*12+11 in mon[sid]),
                "jan_count": sum(1 for m in x["months"] if m % 12 == 0), "freq": x["freq"], "fr": x["fr"], "fa": x["fa"]})
json.dump({"calib": {f"{a}-{b}": v for (a,b), v in calib.items()}, "jan": {f"{a}-{b}": v for (a,b), v in jan.items()},
           "p_at": {k: float(np.mean(v)) for k, v in p_at.items()}, "random": float(rand), "top": out},
          open("jan2027_prediction.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for o in out[:40]:
    print(o["rank"], o["id"], o["score"], o["n_months"], o["last_seen"], "D" if o["in_dec26"] else "-", "J%d" % o["jan_count"], o["fr"][:90])
