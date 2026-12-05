import json, collections, math, random
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score

S = json.load(open("subjects.json"))
names = 'jan feb mar apr may jun jul aug sep oct nov dec'.split()
lab = lambda k: f"{names[k%12]}{k//12%100}"
sets = collections.defaultdict(set)
for x in S:
    for m in x["months"]: sets[m].add(x["id"])
ALL = sorted(sets)
M0 = ALL[0]
mon = {x["id"]: set(x["months"]) for x in S}
first = {x["id"]: min(x["months"]) for x in S}

def ovl(a, b): return len(a & b) / max(1, min(len(a), len(b)))

def analog_sets(T, k=3):
    """Find the k earlier months most similar to month T-1 (searching < T-1),
    and return their successors' sets (S+1) -- 'what came next last time'."""
    prev = T - 1
    if prev not in sets: return []
    cands = sorted(((ovl(sets[prev], sets[u]), u) for u in ALL if u < prev - 1 and u + 1 < T and (u+1) in sets), reverse=True)[:k]
    return [(v, sets[u + 1]) for v, u in cands]

def features(sid, T, analogs):
    h = [m for m in mon[sid] if m < T]
    n = len(h)
    age = T - first[sid]
    last_gap = T - max(h) if h else 99
    f = {
        "n_all": n,
        "n_12": sum(1 for m in h if m >= T - 12),
        "n_6": sum(1 for m in h if m >= T - 6),
        "n_3": sum(1 for m in h if m >= T - 3),
        "in_1": int(T - 1 in mon[sid]),
        "in_2": int(T - 2 in mon[sid]),
        "in_3": int(T - 3 in mon[sid]),
        "same_m_12": int(T - 12 in mon[sid]),
        "same_m_24": int(T - 24 in mon[sid]),
        "same_cal_month_n": sum(1 for m in h if (T - m) % 12 == 0),
        "last_gap": min(last_gap, 40),
        "age": age,
        "rate": n / max(1, age),
        "decay3": sum(0.5 ** ((T - m) / 3) for m in h),
        "decay8": sum(0.5 ** ((T - m) / 8) for m in h),
        "analog": sum(v for v, st in analogs if sid in st),
    }
    return f

FEATS = None
def build(T):
    an = analog_sets(T)
    rows, ys, ids = [], [], []
    for x in S:
        sid = x["id"]
        if first[sid] >= T: continue  # not yet in the pool
        f = features(sid, T, an)
        rows.append(f); ys.append(int(T in mon[sid])); ids.append(sid)
    return rows, ys, ids

def mat(rows):
    global FEATS
    FEATS = FEATS or list(rows[0].keys())
    return np.array([[r[k] for k in FEATS] for r in rows], dtype=float)

def prec_at(scores, ys, k):
    order = np.argsort(-np.asarray(scores))[:k]
    return sum(ys[i] for i in order) / k

# --- rolling-origin backtest ---
TARGETS = [t for t in ALL if t >= 2024*12 + 6 and t <= 2026*12 + 11]   # Jul24..Dec26 (Dec26 partial)
TRAIN_START = 2023*12 + 11
cache = {T: build(T) for T in ALL if T >= TRAIN_START}
K = [10, 20, 30]
res = collections.defaultdict(lambda: collections.defaultdict(list))
per_month = []
for T in TARGETS:
    tr = [t for t in cache if t < T]
    Xtr = np.vstack([mat(cache[t][0]) for t in tr]); ytr = np.concatenate([cache[t][1] for t in tr])
    rows, ys, ids = cache[T]; X = mat(rows); ys = np.array(ys)
    lr = LogisticRegression(max_iter=2000, C=0.5, class_weight=None).fit((Xtr - Xtr.mean(0)) / (Xtr.std(0) + 1e-9), ytr)
    p_lr = lr.predict_proba((X - Xtr.mean(0)) / (Xtr.std(0) + 1e-9))[:, 1]
    gb = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, max_depth=3, min_samples_leaf=40, l2_regularization=1.0, random_state=0).fit(Xtr, ytr)
    p_gb = gb.predict_proba(X)[:, 1]
    rank = lambda p: np.argsort(np.argsort(-p))
    ens = -(rank(p_lr) + rank(p_gb)) / 2.0
    fi = {k: i for i, k in enumerate(FEATS)}
    models = {
        "random": np.random.RandomState(T).rand(len(ys)),
        "popularity(n_all)": X[:, fi["n_all"]] + 1e-3 * X[:, fi["decay8"]],
        "recency(decay3)": X[:, fi["decay3"]],
        "last_month": X[:, fi["in_1"]] + 1e-3 * X[:, fi["n_all"]],
        "analog(successor)": X[:, fi["analog"]] + 1e-3 * X[:, fi["n_all"]],
        "logistic": p_lr, "gboost": p_gb, "ensemble": ens,
    }
    actual_total = len(sets[T])  # includes brand-new subjects (unpredictable)
    row = {"T": lab(T), "n_actual": actual_total, "n_new": sum(1 for s in sets[T] if first[s] == T), "pool": len(ys)}
    for name, sc in models.items():
        for k in K:
            res[name][f"P@{k}"].append(prec_at(sc, ys, k))
        res[name]["AUC"].append(roc_auc_score(ys, sc) if 0 < ys.sum() < len(ys) else float("nan"))
        top30 = np.argsort(-np.asarray(sc))[:30]
        res[name]["recall@30"].append(sum(ys[i] for i in top30) / actual_total)
        row[name] = prec_at(sc, ys, 20)
    per_month.append(row)

print("Backtest Jul 2024 – Dec 2026 (", len(TARGETS), "target months; Dec 2026 partial)")
print(f"{'model':20s}" + "".join(f"{m:>11s}" for m in ["P@10","P@20","P@30","recall@30","AUC"]))
for name in res:
    print(f"{name:20s}" + "".join(f"{np.nanmean(res[name][m]):11.3f}" for m in ["P@10","P@20","P@30","recall@30","AUC"]))
print("\nPer-month P@20 (share of top-20 picks that really appeared):")
cols = ["random","popularity(n_all)","recency(decay3)","analog(successor)","logistic","gboost","ensemble"]
print(f"{'month':7s}{'n':>4s}{'new':>4s} " + " ".join(f"{c[:9]:>9s}" for c in cols))
for r in per_month:
    print(f"{r['T']:7s}{r['n_actual']:4d}{r['n_new']:4d} " + " ".join(f"{r[c]:9.2f}" for c in cols))
json.dump({"feats": FEATS}, open("feats.json", "w"))
