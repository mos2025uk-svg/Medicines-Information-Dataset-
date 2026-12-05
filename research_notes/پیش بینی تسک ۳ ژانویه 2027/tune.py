import json, itertools, numpy as np, collections
exec(open("model.py").read().split("# --- rolling-origin backtest ---")[0])
TR = [t for t in ALL if 2024*12+6 <= t <= 2025*12+11]   # tune
TE = [t for t in ALL if 2026*12 <= t <= 2026*12+11]     # test (Dec26 partial)
cache = {T: build(T) for T in TR + TE}
def score(rows, w):
    a, b, h, c, d = w
    out = []
    for r in rows:
        dec = r["decay3"] if h == 3 else r["decay8"]
        out.append(a * r["n_all"] + b * dec + c * r["same_cal_month_n"] + d * r["analog"] - (0 if r["in_1"] == 0 else w_last))
    return np.array(out)
def evalset(Ts, w, k=20):
    v = []
    for T in Ts:
        rows, ys, ids = cache[T]; sc = score(rows, w)
        o = np.argsort(-sc)[:k]; v.append(sum(ys[i] for i in o) / k)
    return np.mean(v)
best = []
for w_last in [0, 0.5, 1.5]:
    for a, b, h, c, d in itertools.product([1], [0, 0.5, 1, 2, 4], [3, 8], [0, 0.5, 1, 2], [0, 0.5, 1, 2]):
        w = (a, b, h, c, d)
        best.append((evalset(TR, w), evalset(TE, w), w, w_last))
best.sort(key=lambda x: -x[0])
print("top configs by TUNE P@20 (Jul24-Dec25) -> TEST P@20 (2026):")
for x in best[:10]: print(f"tune {x[0]:.3f}  test {x[1]:.3f}  w(a,b,h,c,d)={x[2]} last_penalty={x[3]}")
w_last = 0
print("baseline popularity only: tune", round(evalset(TR,(1,0,8,0,0)),3), "test", round(evalset(TE,(1,0,8,0,0)),3))
# January-only check
J = [2025*12, 2026*12]
for x in best[:3]:
    w_last = x[3]
    print("Jan25/Jan26 P@20 with", x[2], [round(evalset([t], x[2]),2) for t in J])
