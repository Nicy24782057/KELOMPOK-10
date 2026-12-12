"""Pengaturan uji: tidak membaca .env asli, tanpa token, dan memakai secret key uji.

  py backend/dashboard/manage.py test api --settings=situs.settings_uji
"""
import os

os.environ['DASHBOARD_ENV_FILE'] = os.devnull
os.environ['DASHBOARD_SECRET_KEY'] = 'kunci-uji-tidak-untuk-produksi'
os.environ['DASHBOARD_INFLUXDB_TOKEN'] = ''
os.environ.pop('DASHBOARD_MEDIA_ROOT', None)

from .settings import *  # noqa: E402,F401,F403

PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']  # uji lebih cepat
