import json, math
from functools import lru_cache
from pathlib import Path

from . import fe

ART = Path(__file__).resolve().parent.parent / "artifacts"
NAME = {"gb": "Gradient Boosting", "rg": "Ridge Regression"}


@lru_cache
def model(): return json.loads((ART / "model.json").read_text())
@lru_cache
def catalog(): return json.loads((ART / "catalog.json").read_text())


def n(x, d=2):
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
def rp(v): return f"Rp {n(v / 1000)} M" if v >= 1000 else f"Rp {n(v, 0)} jt"


def defaults(brand, mdl):
    d = catalog()["defaults"]
    return d.get(f"{brand}|{mdl}") or d.get(f"{brand}|") or next(iter(d.values()))


def spec_text(d):
    return "Spesifikasi diambil dari data: " + ", ".join([
        f"{n(d['hp'], 0)} HP" if d["hp"] else "HP tidak diketahui", f"{n(d['liter'], 1)} L" if d["liter"] else "kapasitas tidak diketahui",
        f"{d['cyl']} silinder" if d["cyl"] else "silinder tidak diketahui", "transmisi " + fe.TRANS[d["trans"]].lower()]) + "."


def _walk(t, x):
    i = 0
    while t["l"][i] != -1:
        i = t["l"][i] if x[t["f"][i]] <= t["t"][i] else t["r"][i]
    return t["v"][i]


def project(inp, h, annual, **over):
    M = model(); P = M["params"]; J = {**inp, **over}
    tb = fe.te_value(P, "brand", J["brand"])
    tm = fe.te_value(P, "model", J["model"]) if J["model"] else tb
    out = {"gb": [], "rg": []}
    for k in range(h + 1):
        x = fe.featurize({**J, "year": J["year"] - k, "mileage": J["mileage"] + k * annual}, P, tb, tm)
        out["gb"].append(math.exp(M["gb"]["init"] + M["gb"]["lr"] * sum(_walk(t, x) for t in M["gb"]["trees"])))
        r = M["rg"]
        out["rg"].append(math.exp(r["b"] + sum(w * (v - m) / s for w, v, m, s in zip(r["w"], x, r["mu"], r["sd"]))))
    return out


def advise(inp, h, an, Pj):
    M = model(); b = M["best"]; p = Pj[b]; c = M["params"]; A = []; yr = fe.REF_YEAR + h
    add = lambda l, t, d: A.append({"l": l, "tag": {"w": "Perhatian", "ok": "Baik", "i": "Info"}[l], "t": t, "d": d})
    tot, per = 1 - p[h] / p[0], 1 - (p[h] / p[0]) ** (1 / h)
    add("w" if per > .12 else "ok" if per < .06 else "i", "Depresiasi " + ("tinggi" if per > .12 else "rendah" if per < .06 else "sedang"),
        f"Nilai turun {n(tot * 100, 0)}% dalam {h} tahun (rata-rata {n(per * 100, 1)}% per tahun, dari {rp(p[0])} menjadi {rp(p[h])}). "
        + ("Pertimbangkan menjual dalam 1–2 tahun." if per > .12 else "Menahan mobil ini tidak banyak merugikan." if per < .06 else "Evaluasi keputusan jual atau tahan setiap tahun."))
    if h >= 2:
        k, m = max(((i, p[i - 1] - p[i]) for i in range(1, h + 1)), key=lambda z: z[1])
        if m > 0: add("i", f"Penurunan terbesar terjadi pada {fe.REF_YEAR + k}", f"Nilai turun {rp(m)} pada tahun itu, periode paling mahal untuk menahan mobil.")
    if an > c["kpy"] * 1.3:
        g = project(inp, h, round(c["kpy"]))[b][h] - p[h]
        if g > 0: add("w", "Pemakaian di atas rata-rata", f"{n(an, 0)} per tahun, median data {n(c['kpy'], 0)}. Menurunkannya ke rata-rata menahan nilai sekitar {rp(g)} pada {yr}.")
    elif an < c["kpy"] * .7:
        add("ok", "Pemakaian rendah", f"{n(an, 0)} per tahun, di bawah median data ({n(c['kpy'], 0)}). Tonjolkan saat negosiasi harga.")
    if inp["acc"] != 0:
        g = project(inp, 0, an, acc=0)[b][0] - p[0]
        if g / p[0] > .01:
            add("w", "Riwayat kecelakaan menekan harga" if inp["acc"] == 1 else "Riwayat kecelakaan belum diketahui",
                f"Tanpa catatan kecelakaan, estimasi saat ini sekitar {rp(g)} ({n(g / p[0] * 100, 0)}%) lebih tinggi. "
                + ("Siapkan bukti perbaikan dan inspeksi independen untuk menekan diskon." if inp["acc"] == 1 else "Lengkapi riwayatnya lewat cek VIN sebelum menjual."))
    if inp["clean"] == 0:
        g = project(inp, 0, an, clean=1)[b][0] - p[0]
        if g / p[0] > .01: add("w", "Clean title belum terverifikasi", f"Dengan status clean title, estimasi saat ini sekitar {rp(g)} ({n(g / p[0] * 100, 0)}%) lebih tinggi. Urus verifikasi dokumen lebih dulu.")
    gap = abs(Pj["gb"][0] - Pj["rg"][0]) / ((Pj["gb"][0] + Pj["rg"][0]) / 2)
    lo, hi = min(Pj["gb"][0], Pj["rg"][0]), max(Pj["gb"][0], Pj["rg"][0])
    if gap > .15: add("w", "Kedua model berbeda jauh", f"Selisih {n(gap * 100, 0)}% pada estimasi saat ini. Baca sebagai kisaran {rp(lo)} sampai {rp(hi)} dan cocokkan dengan harga pasar.")
    else: add("ok", "Kedua model sepakat", f"Selisih hanya {n(gap * 100, 0)}% pada estimasi saat ini, jadi hasilnya cukup konsisten.")
    if inp["mileage"] + h * an > c["clip_m"][1]:
        add("i", "Jarak tempuh melewati batas data", f"Pada {yr} jarak tempuh {n(inp['mileage'] + h * an, 0)} melampaui persentil 99 data latih ({n(c['clip_m'][1], 0)}). Nilainya di-clip, jadi penurunan setelah titik itu bisa terlalu optimistis.")
    r2 = M["mt"][b]["r2"]
    if r2 < .8: add("w", "Skor model masih rendah", f"R² uji {n(r2, 3)}. Aktifkan lebih banyak fitur di core/fe.py (ACTIVE) lalu jalankan python train.py.")
    return A


def analyze(inp, h, an):
    M = model(); b = M["best"]; o = "rg" if b == "gb" else "gb"
    Pj = project(inp, h, an)
    name = f"{inp['brand']} {inp['model'] or ''} {inp['year']}".replace("  ", " ")
    return {"name": name, "best": NAME[b], "other": NAME[o], "r2": M["mt"][b]["r2"], "now": rp(Pj[b][0]), "end": rp(Pj[b][h]), "yr": fe.REF_YEAR + h,
            "years": [fe.REF_YEAR + k for k in range(h + 1)], "rows": [(fe.REF_YEAR + k, rp(Pj["gb"][k]), rp(Pj["rg"][k])) for k in range(h + 1)],
            "chart": {"type": "line", "fmt": "rp", "min": 0, "data": {"labels": [fe.REF_YEAR + k for k in range(h + 1)], "datasets": [
                {"label": NAME[b], "data": [round(v, 1) for v in Pj[b]], "color": "a"}, {"label": NAME[o], "data": [round(v, 1) for v in Pj[o]], "color": "b", "dash": True}]}},
            "advice": advise(inp, h, an, Pj)}
