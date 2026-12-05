import numpy as np
exec(open("final.py").read().split("# --- predict January 2027 ---")[0].split("# empirical hit rate")[0])
BT = [t for t in ALL if 2024*12+6 <= t <= 2026*12+10]
for K in [20, 40, 60, 80, 100, 150]:
    rec = []; recj = []
    for T in BT:
        rows, ys, ids = build(T); sc = np.array([score(r) for r in rows]); o = np.argsort(-sc)[:K]
        r = sum(ys[i] for i in o) / len(sets[T]); rec.append(r)
        if T % 12 == 0: recj.append(round(r, 2))
    print(f"top {K:3d}: covers {np.mean(rec)*100:4.0f}% of a month's subjects on average (median {np.median(rec)*100:.0f}%); Jan25/Jan26: {recj}")
print("share of subjects per month that were brand-new:", round(np.mean([sum(1 for s in sets[T] if first[s]==T)/len(sets[T]) for T in BT])*100), "%")
