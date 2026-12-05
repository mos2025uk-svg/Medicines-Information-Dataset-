import json, collections, math
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans
exec(open("model.py").read().split("# --- rolling-origin backtest ---")[0])

IDS = [x["id"] for x in S]; IDX = {s: i for i, s in enumerate(IDS)}
MONTHS = list(range(ALL[0], 2026*12 + 12))
A = np.zeros((len(IDS), len(MONTHS)))
for x in S:
    for m in x["months"]: A[IDX[x["id"]], m - ALL[0]] = 1
col = lambda T: T - ALL[0]

# --- semantic themes from the French text (TF-IDF + KMeans) ---
stop = "le la les de des du un une et en est il elle on que qu qui pour pas plus ou au aux a à ce cette ces se sa son ses vous votre vos nous notre nos d l s y ne dans par sur avec être avoir faut selon pensez pensez-vous qu’en quel quelle quels quelles pourquoi est-ce êtes-vous accord avis opinion".split()
fr = [x["fr"].lower().replace("’", "'") for x in S]
tf = TfidfVectorizer(stop_words=stop, ngram_range=(1, 2), min_df=2, sublinear_tf=True).fit_transform(fr)
theme = KMeans(n_clusters=45, n_init=10, random_state=0).fit_predict(tf)
TH = {IDS[i]: theme[i] for i in range(len(IDS))}
simtxt = (tf @ tf.T).toarray(); np.fill_diagonal(simtxt, 0)

def scores_for(T):
    rows, ys, ids = build(T)
    H = A[:, :col(T)]                      # history strictly before T
    w = 0.5 ** ((col(T) - 1 - np.arange(H.shape[1])) / 8.0)
    out = {k: [] for k in ["base", "hazard", "cooc", "nmf", "rhythm", "theme", "textnb"]}
    # population hazard table from history: P(appear | gap, n bucket), using months < T only
    hz = collections.defaultdict(lambda: [1.0, 6.0])  # Beta prior ~14%
    for t in range(ALL[0] + 6, T):
        for x in S:
            h = [m for m in x["months"] if m < t]
            if not h: continue
            g = min(t - max(h), 24); nb = min(len(h) // 4, 6)
            hz[(g, nb)][0] += (t in mon[x["id"]]); hz[(g, nb)][1] += 1
    # co-occurrence (cosine between subjects over past months), seeded by last 3 months
    Hn = H / (np.linalg.norm(H, axis=1, keepdims=True) + 1e-9)
    C = Hn @ Hn.T; np.fill_diagonal(C, 0)
    seed = np.zeros(len(IDS))
    for lag, wt in [(1, 1.0), (2, 0.6), (3, 0.4)]:
        if col(T) - lag >= 0: seed += wt * A[:, col(T) - lag]
    cooc = C @ seed
    # NMF latent "series": forecast each component's activity by its recent level
    k = max(2, min(12, H.shape[1] - 1))
    nm = NMF(n_components=k, init="nndsvda", max_iter=600, random_state=0)
    Wm = nm.fit_transform(H); Hm = nm.components_
    act = (Hm[:, -6:] * w[-6:]).sum(1) / w[-6:].sum()
    nmf = Wm @ act
    # semantic: theme heat and text-neighbour heat
    rec = H @ w
    th_heat = collections.defaultdict(float)
    for s in IDS: th_heat[TH[s]] += rec[IDX[s]]
    txt = simtxt @ rec
    for r, sid in zip(rows, ids):
        i = IDX[sid]
        base = r["n_all"] + 4 * r["decay8"] + r["same_cal_month_n"] + 0.5 * r["analog"]
        h = [m for m in mon[sid] if m < T]
        g = min(T - max(h), 24); nb = min(len(h) // 4, 6); a, b = hz[(g, nb)]
        gaps = np.diff(sorted(h))
        rhythm = 0.0
        if len(gaps) >= 2:
            rhythm = float(np.mean(np.exp(-0.5 * ((gaps - (T - max(h))) / 1.0) ** 2)))
        out["base"].append(base); out["hazard"].append(a / b); out["cooc"].append(cooc[i])
        out["nmf"].append(nmf[i]); out["rhythm"].append(rhythm)
        out["theme"].append(th_heat[TH[sid]] - rec[i]); out["textnb"].append(txt[i])
    return {k: np.array(v) for k, v in out.items()}, np.array(ys), ids

TARGETS = [t for t in ALL if 2024*12 + 6 <= t <= 2026*12 + 10]
cache = {T: scores_for(T) for T in [t for t in ALL if t >= 2024*12] }
def p_at(sc, ys, k): o = np.argsort(-sc)[:k]; return ys[o].mean()
def cover(sc, ys, T, k): o = np.argsort(-sc)[:k]; return ys[o].sum() / len(sets[T])
rk = lambda v: np.argsort(np.argsort(-v)).astype(float)
res = collections.defaultdict(lambda: collections.defaultdict(list))
names = ["base", "hazard", "cooc", "nmf", "rhythm", "theme", "textnb"]
for T in TARGETS:
    sc, ys, ids = cache[T]
    # stacking: logistic regression on all signals, trained on earlier months only (from Jan 2024)
    tr = [t for t in cache if t < T]
    Xtr = np.vstack([np.column_stack([cache[t][0][n] for n in names]) for t in tr]); ytr = np.concatenate([cache[t][1] for t in tr])
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-9
    lr = LogisticRegression(max_iter=3000, C=0.3).fit((Xtr - mu) / sd, ytr)
    X = np.column_stack([sc[n] for n in names])
    stack = lr.predict_proba((X - mu) / sd)[:, 1]
    borda = -(rk(sc["base"]) + rk(sc["hazard"]) + rk(sc["cooc"]) + rk(sc["nmf"]))
    allm = dict(sc); allm["stack(LR)"] = stack; allm["borda(base+haz+cooc+nmf)"] = borda
    allm["random"] = np.random.RandomState(T).rand(len(ys))
    for n, v in allm.items():
        res[n]["P@10"].append(p_at(v, ys, 10)); res[n]["P@20"].append(p_at(v, ys, 20))
        res[n]["cov@60"].append(cover(v, ys, T, 60))
        if T % 12 == 0: res[n]["Jan P@20"].append(p_at(v, ys, 20))
        if T >= 2026*12: res[n]["2026 P@20"].append(p_at(v, ys, 20))
print(f"Backtest {len(TARGETS)} months (Jul24–Nov26)")
print(f"{'method':28s}{'P@10':>7s}{'P@20':>7s}{'cov@60':>8s}{'2026 P@20':>10s}  Jan25/Jan26 P@20")
for n in sorted(res, key=lambda n: -np.mean(res[n]["P@20"])):
    r = res[n]
    print(f"{n:28s}{np.mean(r['P@10']):7.3f}{np.mean(r['P@20']):7.3f}{np.mean(r['cov@60']):8.3f}{np.mean(r['2026 P@20']):10.3f}  {[round(x,2) for x in r['Jan P@20']]}")
import pickle; pickle.dump({"TH": TH}, open("themes.pkl", "wb"))
