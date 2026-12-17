import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ON_VERCEL = bool(os.environ.get("VERCEL"))
DEBUG = not ON_VERCEL
SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-ganti-di-vercel")
ALLOWED_HOSTS = os.environ.get("ALLOWED_HOSTS", ".vercel.app,localhost,127.0.0.1").split(",")
INSTALLED_APPS = ["django.contrib.staticfiles", "core"]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.common.CommonMiddleware",
]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates", "DIRS": [BASE_DIR / "templates"], "APP_DIRS": False,
              "OPTIONS": {"context_processors": ["django.template.context_processors.request"]}}]
DATABASES = {}  # tanpa database: model dibaca dari artifacts/*.json
LANGUAGE_CODE = "id"
TIME_ZONE = "Asia/Jakarta"
USE_TZ = True
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
WHITENOISE_USE_FINDERS = True  # file statis dilayani langsung, tanpa collectstatic
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
