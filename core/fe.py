"""Feature engineering murni-Python. Dipakai train.py dan aplikasi web agar hasilnya identik."""
import re

REF_YEAR = 2026
TRANS = ["Otomatis", "Manual", "CVT", "Dual-clutch", "Lainnya"]
# Hapus nama dari daftar ini untuk menonaktifkan fitur, lalu jalankan ulang: python train.py
ACTIVE = ["age", "km", "kpy", "brand", "model", "fuel", "acc", "clean", "hp", "liter", "cyl", "trans", "gear"]
LABEL = {"age": "Umur kendaraan", "km": "Jarak tempuh (log)", "kpy": "Km per tahun", "brand": "Merek (target encoding)",
         "model": "Model (target encoding)", "fuel": "Bahan bakar (one-hot)", "acc": "Riwayat kecelakaan", "clean": "Clean title",
         "hp": "Tenaga (HP)", "liter": "Kapasitas mesin (L)", "cyl": "Jumlah silinder", "trans": "Tipe transmisi (one-hot)",
         "gear": "Jumlah percepatan"}


def _num(rx, s, lo, hi):
    m = re.search(rx, s, re.I)
    if m and lo <= float(m.group(1)) <= hi:
        return float(m.group(1))


def _cyl(s):
    for rx in (r"(\d+)\s*Cylinder", r"\bV(\d{1,2})\b", r"\b[IH](\d)\b", r"(?:Straight|Flat)\s*(\d)"):
        v = _num(rx, s, 2, 16)
        if v:
            return int(v)


def trans_type(s):
    s = s.lower()
    if "cvt" in s or "variable" in s: return 2
    if "dct" in s or "dual clutch" in s or "dual-clutch" in s or "pdk" in s: return 3
    if "m/t" in s or "manual" in s: return 1
    if "a/t" in s or "automatic" in s or "dual shift" in s or s.strip() == "auto": return 0
    return 4


def clean_row(r):
    e, t, acc = str(r["engine"]), str(r["transmission"]), str(r["accident"])
    gear = _num(r"(\d+)-Speed", t, 1, 10)
    return {"brand": r["brand"], "model": r["model"], "year": int(r["model_year"]), "mileage": float(r["milage"]), "fuel": r["fuel_type"],
            "acc": 0 if acc == "None reported" else 1 if acc.startswith("At least") else 2,
            "clean": 1 if r["clean_title"] == "Yes" else 0,
            "hp": _num(r"(\d+(?:\.\d+)?)\s*HP", e, 40, 1500), "liter": _num(r"(\d+(?:\.\d+)?)\s*(?:L\b|Liter)", e, .6, 9),
            "cyl": _cyl(e), "gear": int(gear) if gear else None, "trans": trans_type(t)}


def te_value(P, key, name):
    s, n = P["te"][key].get(name, (0, 0))
    return (s + P["K"][key] * P["gm"]) / (n + P["K"][key])


def featurize(c, P, tb, tm, names=None):
    on, v, md = P["active"], [], P["med"]

    def a(g, n, x):
        v.append(float(x))
        if names is not None:
            names.append((g, n))

    age = max(REF_YEAR - c["year"], 1)
    mi = min(max(c["mileage"], P["clip_m"][0]), P["clip_m"][1])
    kp = min(max(c["mileage"] / age, P["clip_k"][0]), P["clip_k"][1])
    import math
    if "age" in on: a("age", "umur", age)
    if "km" in on: a("km", "log1p(milage)", math.log1p(mi))
    if "kpy" in on: a("kpy", "log1p(km per tahun)", math.log1p(kp))
    if "brand" in on: a("brand", "encoding merek", tb)
    if "model" in on: a("model", "encoding model", tm)
    if "fuel" in on:
        for f in P["fuels"]: a("fuel", "bbm: " + f, c["fuel"] == f)
    if "acc" in on:
        a("acc", "kecelakaan", c["acc"] == 1); a("acc", "kecelakaan tak diketahui", c["acc"] == 2)
    if "clean" in on: a("clean", "clean title", c["clean"])
    for g, k in (("hp", "hp"), ("liter", "liter"), ("cyl", "cyl"), ("gear", "gear")):
        if g in on:
            a(g, g, md[k] if c[k] is None else c[k]); a(g, g + " hilang", c[k] is None)
    if "trans" in on:
        for j, t in enumerate(TRANS): a("trans", "transmisi: " + t, c["trans"] == j)
    return v
