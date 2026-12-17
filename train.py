"""Latih Ridge + Gradient Boosting, lalu ekspor ke artifacts/*.json (inferensi di web murni Python).
Jalankan: pip install -r requirements-dev.txt && python train.py"""
import json
from collections import Counter

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

from core import fe

df = pd.read_csv("data_raw/dataset_clean_cars.csv")
rows = [fe.clean_row(r) for r in df.to_dict("records")]
price = (df.price / 1e6).to_numpy()  # juta Rupiah
y = np.log(price)
N = len(rows)
idx = np.random.RandomState(42).permutation(N)
nt = round(N * .2)
ts, tr = idx[:nt], idx[nt:]

def q(a, x): return float(a[min(len(a) - 1, int(x * len(a)))])
def med(k): return float(np.median([rows[i][k] for i in tr if rows[i][k] is not None]))

mi = np.sort([rows[i]["mileage"] for i in tr])
kp = np.sort([rows[i]["mileage"] / max(fe.REF_YEAR - rows[i]["year"], 1) for i in tr])
P = {"fuels": list(df.fuel_type.value_counts().index), "active": fe.ACTIVE, "med": {k: med(k) for k in ("hp", "liter", "cyl", "gear")},
     "clip_m": [q(mi, .01), q(mi, .99)], "clip_k": [q(kp, .01), q(kp, .99)], "kpy": float(np.median(kp)),
     "K": {"brand": 10, "model": 5}, "gm": float(y[tr].mean())}

def te_fit(key, ids):
    t = {}
    for i in ids:
        s, n = t.get(rows[i][key], (0.0, 0))
        t[rows[i][key]] = (s + y[i], n + 1)
    return {k: [float(s), n] for k, (s, n) in t.items()}

P["te"] = {k: te_fit(k, tr) for k in ("brand", "model")}

def oof(key):  # 5-fold out-of-fold: baris latih tidak melihat targetnya sendiri
    out = {}
    for f in range(5):
        Q = {**P, "te": {key: te_fit(key, [i for j, i in enumerate(tr) if j % 5 != f])}}
        for j, i in enumerate(tr):
            if j % 5 == f: out[i] = fe.te_value(Q, key, rows[i][key])
    return out

ob, om = oof("brand"), oof("model")
names = []
fe.featurize(rows[0], P, 0, 0, names)
Xa = np.array([fe.featurize(rows[i], P, ob[i], om[i]) for i in tr])
Xb = np.array([fe.featurize(rows[i], P, fe.te_value(P, "brand", rows[i]["brand"]), fe.te_value(P, "model", rows[i]["model"])) for i in ts])
ya, yb = y[tr], y[ts]

sc = StandardScaler().fit(Xa)
rg = Ridge(alpha=5).fit(sc.transform(Xa), ya)
gb = GradientBoostingRegressor(n_estimators=250, max_depth=4, learning_rate=.08, subsample=.8, random_state=42).fit(Xa, ya)

def ev(p, yt, pt):
    qv = np.exp(p)
    return {"r2": float(1 - ((yt - p) ** 2).sum() / ((yt - yt.mean()) ** 2).sum()), "rmse": float(np.sqrt(((yt - p) ** 2).mean())),
            "mae": float(abs(qv - pt).mean()), "md": float(np.median(abs(qv - pt) / pt) * 100)}

mt = {}
for k, f in (("rg", lambda X: rg.predict(sc.transform(X))), ("gb", gb.predict)):
    a, b = ev(f(Xb), yb, price[ts]), ev(f(Xa), ya, price[tr])
    mt[k] = {**a, "r2tr": b["r2"], "gap": b["r2"] - a["r2"]}

def grp(w):
    o = {}
    for (g, _), x in zip(names, w): o[g] = o.get(g, 0) + float(x)
    s = sum(o.values()) or 1
    return {g: v / s * 100 for g, v in o.items()}

trees = [{"f": e.tree_.feature.tolist(), "t": [round(float(x), 5) for x in e.tree_.threshold], "l": e.tree_.children_left.tolist(),
          "r": e.tree_.children_right.tolist(), "v": [round(float(x), 6) for x in e.tree_.value[:, 0, 0]]} for e in gb.estimators_[:, 0]]

dd = df.assign(juta=price)
top = dd.brand.value_counts().head(10).index
byb = dd[dd.brand.isin(top)].groupby("brand").juta.median().sort_values()
yr = dd[dd.model_year >= 2005].groupby("model_year").juta.agg(["median", "count"])
yr = yr[yr["count"] >= 15]
sk = lambda a: float(pd.Series(a).skew())
meta = {"n": N, "ntr": len(tr), "nts": len(ts), "brands": int(df.brand.nunique()), "models": int(df[["brand", "model"]].drop_duplicates().shape[0]),
        "price_med": float(np.median(price)), "year_min": int(df.model_year.min()), "year_max": int(df.model_year.max()),
        "n_engine": int(df.engine.nunique()), "n_trans": int(df.transmission.nunique()),
        "cov": {k: float(np.mean([r[k] is not None for r in rows]) * 100) for k in ("hp", "liter", "cyl", "gear")},
        "skew": [sk(price[tr]), sk(ya), sk(mi), sk(np.log1p(np.clip(mi, *P["clip_m"])))],
        "clipped": int(((mi < P["clip_m"][0]) | (mi > P["clip_m"][1])).sum()),
        "charts": {"brand": {"labels": list(byb.index), "data": [round(float(v), 1) for v in byb]},
                   "year": {"labels": [int(i) for i in yr.index], "data": [round(float(v), 1) for v in yr["median"]]},
                   "acc": {"labels": ["Tidak ada", "Ada kecelakaan", "Tidak diketahui"],
                           "data": [round(float(dd[dd.accident == k].juta.median()), 1) for k in ("None reported", "At least 1 accident or damage reported", "Unknown")]}}}
art = {"params": P, "names": names, "rg": {"b": float(rg.intercept_), "w": rg.coef_.tolist(), "mu": sc.mean_.tolist(), "sd": sc.scale_.tolist()},
       "gb": {"init": float(gb.init_.predict(Xa[:1])[0]), "lr": .08, "trees": trees}, "mt": mt, "best": "gb" if mt["gb"]["r2"] >= mt["rg"]["r2"] else "rg",
       "ip": {"gb": grp(gb.feature_importances_), "rg": grp(np.abs(rg.coef_))}, "meta": meta}
json.dump(art, open("artifacts/model.json", "w"), separators=(",", ":"))

def summ(rs):
    m = lambda k: [r[k] for r in rs if r[k] is not None]
    md = lambda k: float(np.median(m(k))) if m(k) else None
    ri = lambda k: int(round(md(k))) if m(k) else None
    return {"year": int(np.median([r["year"] for r in rs])), "mileage": int(np.median([r["mileage"] for r in rs])),
            "fuel": Counter(r["fuel"] for r in rs).most_common(1)[0][0], "hp": md("hp"), "liter": md("liter"), "cyl": ri("cyl"), "gear": ri("gear"),
            "trans": Counter(r["trans"] for r in rs).most_common(1)[0][0]}

g, gb_ = {}, {}
for r in rows:
    g.setdefault((r["brand"], r["model"]), []).append(r); gb_.setdefault(r["brand"], []).append(r)
cat = {"brands": [b for b, _ in Counter(r["brand"] for r in rows).most_common()], "models": {}, "defaults": {}}
for (b, m), rs in sorted(g.items(), key=lambda kv: -len(kv[1])):
    cat["models"].setdefault(b, []).append(m); cat["defaults"][f"{b}|{m}"] = summ(rs)
for b, rs in gb_.items(): cat["defaults"][f"{b}|"] = summ(rs)
json.dump(cat, open("artifacts/catalog.json", "w"), separators=(",", ":"))
for k in ("gb", "rg"): print(k, {a: round(b, 3) for a, b in mt[k].items()})
