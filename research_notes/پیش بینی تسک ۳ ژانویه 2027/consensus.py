import json, numpy as np
src = open("creative.py").read().split("TARGETS = [t for t in ALL")[0]
exec(src)
names = ["base", "hazard", "cooc", "nmf", "rhythm", "theme", "textnb"]
trainT = [t for t in ALL if 2024*12 <= t <= 2026*12 + 10]
cache = {T: scores_for(T) for T in trainT}
Xtr = np.vstack([np.column_stack([cache[t][0][n] for n in names]) for t in trainT]); ytr = np.concatenate([cache[t][1] for t in trainT])
mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-9
lr = LogisticRegression(max_iter=3000, C=0.3).fit((Xtr - mu) / sd, ytr)
# calibration check of LR on training months (in-sample, rough)
p_tr = lr.predict_proba((Xtr - mu) / sd)[:, 1]
for lo, hi in [(0, .1), (.1, .2), (.2, .3), (.3, .5), (.5, 1)]:
    m = (p_tr >= lo) & (p_tr < hi)
    if m.sum(): print(f"pred {lo:.1f}-{hi:.1f}: n={m.sum():5d} actual={ytr[m].mean():.2f} mean_pred={p_tr[m].mean():.2f}")
T = 2027*12
sc, _, ids = scores_for(T)
X = np.column_stack([sc[n] for n in names]); prob = lr.predict_proba((X - mu) / sd)[:, 1]
rank = lambda v: np.argsort(np.argsort(-v)) + 1
R = {"base": rank(sc["base"]), "nmf": rank(sc["nmf"]), "rhythm": rank(sc["rhythm"]), "stack": rank(prob)}
byid = {x["id"]: x for x in S}
rows = []
for j, sid in enumerate(ids):
    votes = sum(1 for k in R if R[k][j] <= 20)
    rows.append({"id": sid, "base_rank": int(R["base"][j]), "nmf_rank": int(R["nmf"][j]), "rhythm_rank": int(R["rhythm"][j]),
                 "stack_rank": int(R["stack"][j]), "votes_top20": votes, "prob": float(prob[j]),
                 "fr": byid[sid]["fr"], "fa": byid[sid]["fa"], "theme": int(TH[sid])})
rows.sort(key=lambda r: (-r["votes_top20"], r["base_rank"]))
json.dump(rows, open("consensus_jan2027.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("expected # of pool subjects in Jan (sum of probs):", round(float(prob.sum()), 1))
for r in rows[:30]:
    print(r["votes_top20"], r["base_rank"], r["nmf_rank"], r["rhythm_rank"], r["stack_rank"], f"{r['prob']:.2f}", r["fr"][:80])
