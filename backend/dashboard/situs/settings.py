"""Pengaturan Django API dashboard (S05-W11-T07).

Nilai rahasia dan alamat layanan dibaca dari variabel lingkungan. Berkas .env pada root
repositori dimuat otomatis tanpa menimpa variabel yang sudah ada.
"""
import json
import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

ROOT_REPO = Path(__file__).resolve().parents[3]
BASE_DIR = Path(__file__).resolve().parents[1]


def _muat_env(path):
    if not path.is_file():
        return
    for baris in path.read_text(encoding='utf-8-sig').splitlines():
        baris = baris.strip()
        if not baris or baris.startswith('#') or '=' not in baris:
            continue
        kunci, nilai = baris.split('=', 1)
        os.environ.setdefault(kunci.strip(), nilai.strip().strip('"').strip("'"))


_muat_env(Path(os.environ.get('DASHBOARD_ENV_FILE', ROOT_REPO / '.env')))


def _env(nama, bawaan=''):
    return os.environ.get(nama, bawaan).strip()


def _env_bool(nama, bawaan=False):
    nilai = _env(nama)
    return bawaan if not nilai else nilai.lower() in ('1', 'true', 'ya', 'yes', 'on')


def _env_daftar(nama, bawaan=''):
    return [x.strip() for x in _env(nama, bawaan).split(',') if x.strip()]


DEBUG = _env_bool('DASHBOARD_DEBUG')
SECRET_KEY = _env('DASHBOARD_SECRET_KEY')
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured('Isi DASHBOARD_SECRET_KEY di .env (lihat docs/operasional/dashboard-lokal.md).')
    SECRET_KEY = 'django-insecure-hanya-untuk-debug-lokal'
ALLOWED_HOSTS = list(dict.fromkeys(_env_daftar('DASHBOARD_ALLOWED_HOSTS', 'localhost,127.0.0.1') + ['localhost', '127.0.0.1']))
CSRF_TRUSTED_ORIGINS = _env_daftar('DASHBOARD_CSRF_TRUSTED_ORIGINS')

INSTALLED_APPS = [
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'api',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'situs.urls'
WSGI_APPLICATION = 'situs.wsgi.application'
TEMPLATES = []

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': Path(_env('DASHBOARD_DB_PATH') or BASE_DIR / 'db.sqlite3'),
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 10}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'id'
TIME_ZONE = _env('TZ', 'Asia/Jakarta')
USE_I18N = False
USE_TZ = True
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Sesi petugas: cookie HttpOnly; CSRF dibaca frontend dari cookie csrftoken.
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_AGE = int(_env('DASHBOARD_SESI_DETIK', '28800'))
CSRF_COOKIE_SAMESITE = 'Lax'
X_FRAME_OPTIONS = 'DENY'
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
if _env_bool('DASHBOARD_HTTPS'):
    # Untuk akses publik melalui tunnel HTTPS (S06-W14-T07).
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'loggers': {'api': {'handlers': ['console'], 'level': _env('DASHBOARD_LOG_LEVEL', 'INFO')}},
}

# --- Konfigurasi dashboard ---
_KONFIG_PATH = Path(_env('DASHBOARD_CONFIG') or ROOT_REPO / 'configs/dashboard.json')
if not _KONFIG_PATH.is_absolute():
    _KONFIG_PATH = ROOT_REPO / _KONFIG_PATH
DASHBOARD = json.loads(_KONFIG_PATH.read_text(encoding='utf-8'))

_media = Path(_env('DASHBOARD_MEDIA_ROOT') or DASHBOARD.get('media_root', 'data/media'))
DASHBOARD_MEDIA_ROOT = _media if _media.is_absolute() else ROOT_REPO / _media
# Opt-in: dashboard menyajikan tiga MP4 sumber langsung dari folder input.
_replay_input = _env('DASHBOARD_REPLAY_INPUT_ROOT')
DASHBOARD_REPLAY_INPUT_ROOT = (ROOT_REPO / _replay_input).resolve() if _replay_input else None
DASHBOARD_REPLAY_DATA = DEBUG and bool(DASHBOARD_REPLAY_INPUT_ROOT) and _env_bool("DASHBOARD_REPLAY_DATA")
DASHBOARD_NODERED_URL = _env('DASHBOARD_NODERED_URL', 'http://localhost:1880').rstrip('/')
DASHBOARD_INFLUXDB_URL = _env('DASHBOARD_INFLUXDB_URL', 'http://localhost:8086').rstrip('/')
DASHBOARD_INFLUXDB_TOKEN = _env('DASHBOARD_INFLUXDB_TOKEN')
DASHBOARD_INFLUXDB_ORG = _env('INFLUXDB_ORG', 'kelompok-10')
DASHBOARD_INFLUXDB_BUCKET = _env('INFLUXDB_BUCKET', 'traffic')

# Upload media dari proses AI melalui tunnel privat.
DASHBOARD_MEDIA_UPLOAD_TOKEN = _env('DASHBOARD_MEDIA_UPLOAD_TOKEN')
DASHBOARD_MEDIA_UPLOAD_MAX_BYTES = int(_env('DASHBOARD_MEDIA_UPLOAD_MAX_BYTES') or 2 * 1024**3)
