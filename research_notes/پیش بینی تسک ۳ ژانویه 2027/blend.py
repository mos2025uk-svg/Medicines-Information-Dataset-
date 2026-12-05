import numpy as np
src = open("creative.py").read().split("TARGETS = [t for t in ALL")[0]
exec(src)
TR = [t for t in ALL if 2024*12 + 6 <= t <= 2025*12 + 11]; TE = [t for t in ALL if 2026*12 <= t <= 2026*12 + 10]
cache = {T: scores_for(T) for T in TR + TE}
z = lambda v: (v - v.mean()) / (v.std() + 1e-9)
def ev(Ts, lam_n, lam_r, k=20):
    out = []
    for T in Ts:
        sc, ys, _ = cache[T]; s = z(sc["base"]) + lam_n * z(sc["nmf"]) + lam_r * z(sc["rhythm"])
        out.append(ys[np.argsort(-s)[:k]].mean())
    return np.mean(out)
print("lam_nmf lam_rhythm | tune P@20 (Jul24-Dec25) | test P@20 (2026) | test P@10")
for ln in [0, 0.25, 0.5, 1.0]:
    for lr_ in [0, 0.25, 0.5]:
        print(f"{ln:5.2f} {lr_:5.2f} | {ev(TR, ln, lr_):.3f} | {ev(TE, ln, lr_):.3f} | {ev(TE, ln, lr_, 10):.3f}")
