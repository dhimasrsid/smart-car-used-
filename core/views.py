from django.http import JsonResponse
from django.shortcuts import render

from . import fe
from . import predictor as P

N, n, rp = P.NAME, P.n, P.rp


def _bar(labels, data, label, fmt, horiz=False, color="a", **kw):
    return {"type": "bar", "fmt": fmt, "horiz": horiz, "min": 0, **kw, "data": {"labels": labels, "datasets": [{"label": label, "data": data, "color": color}]}}


def home(r):
    M = P.model(); b = M["best"]; cat = P.catalog()
    demo = []
    for brand in ("Toyota", "BMW", "Ford", "Mercedes-Benz", "Porsche"):
        models = cat["models"].get(brand)
        if not models:
            continue
        d = P.defaults(brand, models[0])
        inp = {"brand": brand, "model": models[0], "acc": 0, "clean": 1, **{k: d[k] for k in ("year", "mileage", "fuel", "hp", "liter", "cyl", "gear", "trans")}}
        v = P.project(inp, 10, M["params"]["kpy"])[b]
        demo.append({"brand": brand, "model": models[0], "year": fe.REF_YEAR, "v": [round(x, 1) for x in v]})
    return render(r, "home.html", {"demo": demo, "m": M["meta"], "best": N[b], "r2": n(M["mt"][b]["r2"], 3), "mdape": n(M["mt"][b]["md"], 1)})


def data(r):
    c = P.model()["meta"]["charts"]
    return render(r, "data.html", {"m": P.model()["meta"], "c1": _bar(c["brand"]["labels"], c["brand"]["data"], "Median harga", "rp", True),
                                   "c2": {"type": "line", "fmt": "rp", "min": 0, "data": {"labels": c["year"]["labels"], "datasets": [{"label": "Median harga", "data": c["year"]["data"], "color": "a"}]}},
                                   "c3": _bar(c["acc"]["labels"], c["acc"]["data"], "Median harga", "rp", color="b")})


def model_page(r):
    M = P.model(); mt = M["mt"]
    T = [("R² uji (log harga)", "r2", 1, lambda x: n(x, 3)), ("RMSE uji (log harga)", "rmse", 0, lambda x: n(x, 3)), ("MAE uji", "mae", 0, rp),
         ("Median galat persentase", "md", 0, lambda x: n(x, 1) + "%"), ("R² latih", "r2tr", -1, lambda x: n(x, 3)), ("Selisih R² latih dan uji", "gap", 0, lambda x: n(x, 3))]
    rows = [(l, f(mt["gb"][k]), f(mt["rg"][k]), "" if hb < 0 else ("gb" if (mt["gb"][k] >= mt["rg"][k]) == bool(hb) else "rg")) for l, k, hb, f in T]
    w = M["best"]; o = "rg" if w == "gb" else "gb"; d = abs(mt["gb"]["r2"] - mt["rg"]["r2"])
    verdict = (f"{N[w]} lebih akurat: R² uji {n(mt[w]['r2'], 3)}, unggul {n(d, 3)} dari {N[o]}. "
               + ("Selisih besar menandakan hubungan non-linear yang tidak tertangkap model linear. " if d > .05 else "Selisih kecil, pola harga di skala log cukup linear sehingga model sederhana sudah memadai. ")
               + ("Selisih skor latih dan uji besar, ada indikasi overfitting." if mt[w]["gap"] > .1 else "Selisih skor latih dan uji kecil, overfitting terkendali."))
    g = [k for k in fe.ACTIVE]
    cmp = {"type": "bar", "fmt": "num", "min": 0, "max": 1, "data": {"labels": [N["gb"], N["rg"]], "datasets": [
        {"label": "R² latih", "data": [mt["gb"]["r2tr"], mt["rg"]["r2tr"]], "color": "b"}, {"label": "R² uji", "data": [mt["gb"]["r2"], mt["rg"]["r2"]], "color": "a"}]}}
    imp = {"type": "bar", "fmt": "pct", "horiz": True, "data": {"labels": [fe.LABEL[k] for k in g], "datasets": [
        {"label": N["gb"], "data": [round(M["ip"]["gb"][k], 1) for k in g], "color": "a"}, {"label": N["rg"], "data": [round(M["ip"]["rg"][k], 1) for k in g], "color": "b"}]}}
    return render(r, "model.html", {"rows": rows, "verdict": verdict, "cmp": cmp, "imp": imp, "N": N, "m": M["meta"]})


def transparansi(r):
    M = P.model(); m = M["meta"]; p = M["params"]; on = set(fe.ACTIVE); s = m["skew"]; cv = m["cov"]
    steps = [("Pembagian data", f"{n(m['n'], 0)} baris menjadi {n(m['ntr'], 0)} data latih dan {n(m['nts'], 0)} data uji (acak, seed 42). Semua statistik di bawah dihitung dari data latih saja agar skor uji tidak bocor.", True),
             ("Ekstraksi teks engine", f"{n(m['n_engine'], 0)} label mentah dibaca dengan regex. HP terbaca di {n(cv['hp'], 1)}% baris, liter {n(cv['liter'], 1)}%, silinder {n(cv['cyl'], 1)}%. Sisanya diisi median latih ({n(p['med']['hp'], 0)} HP, {n(p['med']['liter'], 1)} L, {n(p['med']['cyl'], 0)} silinder) dan diberi kolom penanda “hilang”.", bool(on & {"hp", "liter", "cyl"})),
             ("Ekstraksi transmisi", f"{n(m['n_trans'], 0)} label mentah menjadi 5 tipe (otomatis, manual, CVT, dual-clutch, lainnya). Jumlah percepatan terbaca di {n(cv['gear'], 1)}% baris, sisanya median {n(p['med']['gear'], 0)}.", bool(on & {"trans", "gear"})),
             ("Transformasi target", f"price menjadi log(price): skewness {n(s[0])} menjadi {n(s[1])}. Prediksi dikembalikan ke Rupiah dengan exp.", True),
             ("Winsorizing dan log", f"milage dipotong di persentil 1–99 ({n(p['clip_m'][0], 0)}–{n(p['clip_m'][1], 0)}; {n(m['clipped'], 0)} nilai ter-clip) lalu log1p: skewness {n(s[2])} menjadi {n(s[3])}.", bool(on & {"km", "kpy"})),
             ("Fitur turunan", f"umur = {fe.REF_YEAR} − model_year (minimal 1). km per tahun = milage ÷ umur, median latih {n(p['kpy'], 0)}.", bool(on & {"age", "kpy"})),
             ("Target encoding", f"Merek ({m['brands']} kategori) dan model ({n(m['models'], 0)}) diganti rata-rata log harga dengan smoothing (K=10 dan 5). Data latih memakai 5-fold out-of-fold agar tidak melihat targetnya sendiri.", bool(on & {"brand", "model"})),
             ("Kode kategori", "Bahan bakar dan transmisi di-one-hot; kecelakaan menjadi dua penanda (ada, tidak diketahui); clean title menjadi 0 atau 1.", bool(on & {"fuel", "acc", "trans", "clean"})),
             ("Penskalaan", "Ridge memakai z-score (alpha=5). Gradient Boosting memakai 250 pohon, kedalaman 4, learning rate 0,08, subsample 0,8 tanpa penskalaan.", True),
             ("Hasil akhir", f"{len(on)} fitur aktif menjadi {len(M['names'])} kolom.", True)]
    return render(r, "transparansi.html", {"steps": steps, "cols": [x[1] for x in M["names"]],
                                           "feats": [(fe.LABEL[k], k in on) for k in fe.LABEL]})


def api_models(r):
    return JsonResponse({"models": P.catalog()["models"].get(r.GET.get("brand", ""), [])})


def api_defaults(r):
    d = P.defaults(r.GET.get("brand", ""), r.GET.get("model", ""))
    return JsonResponse({**d, "spec": P.spec_text(d)})


def prediksi(r):
    cat, M, g = P.catalog(), P.model(), r.GET
    brands, fuels = cat["brands"], M["params"]["fuels"]
    brand = g.get("brand") or ("Toyota" if "Toyota" in brands else brands[0])
    models = cat["models"].get(brand, [])
    mdl = g.get("model", "") if "brand" in g else (models[0] if models else "")
    d = P.defaults(brand, mdl)
    f = {"brand": brand, "model": mdl, "year": g.get("year", d["year"]), "mileage": g.get("mileage", d["mileage"]), "fuel": g.get("fuel", d["fuel"]),
         "acc": g.get("acc", "0"), "clean": g.get("clean", "1"), "horizon": g.get("horizon", "5"), "annual": g.get("annual", round(M["params"]["kpy"] / 500) * 500)}
    ctx = {"form": f, "brands": brands, "models": models, "fuels": fuels, "spec": P.spec_text(d)}
    if "year" in g:
        try:
            inp = {"brand": brand, "model": mdl or None, "year": int(f["year"]), "mileage": float(f["mileage"]), "fuel": f["fuel"], "acc": int(f["acc"]),
                   "clean": int(f["clean"]), **{k: d[k] for k in ("hp", "liter", "cyl", "gear", "trans")}}
            h, an = int(f["horizon"]), float(f["annual"])
            if not (1974 <= inp["year"] <= fe.REF_YEAR and 0 <= inp["mileage"] <= 1e6 and 1 <= h <= 10 and 500 <= an <= 60000 and brand in brands
                    and inp["fuel"] in fuels and inp["acc"] in (0, 1, 2) and inp["clean"] in (0, 1) and (not mdl or mdl in models)):
                raise ValueError
            ctx["res"] = P.analyze(inp, h, an)
        except (ValueError, TypeError):
            ctx["error"] = "Data tidak valid. Periksa kembali isian formulir."
    return render(r, "prediksi.html", ctx)
