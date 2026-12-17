# Proyeksi Mobil Bekas (Django + Vercel)

Halaman: Beranda, Data, Feature engineering, Model, Prediksi. Tanpa database; model dibaca dari `artifacts/*.json`
dan dijalankan dengan Python murni, jadi di Vercel hanya butuh Django + WhiteNoise.

## Jalankan lokal
    python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    python manage.py runserver

## Ubah fitur / latih ulang
Edit `ACTIVE` di `core/fe.py`, lalu:

    pip install -r requirements-dev.txt
    python train.py            # menimpa artifacts/model.json dan artifacts/catalog.json

## Deploy ke Vercel
1. Push folder ini ke GitHub (sertakan `artifacts/`).
2. Vercel > Add New Project > pilih repo. Framework preset: Other.
3. Environment Variables: `SECRET_KEY` (string acak panjang). Opsional `ALLOWED_HOSTS` untuk domain sendiri (pisahkan koma).
4. Deploy. Atau lewat CLI: `npm i -g vercel && vercel --prod`.
