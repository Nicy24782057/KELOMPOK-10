#!/usr/bin/env python
"""Perintah Django untuk API dashboard (S05-W11-T07).

Dari root repositori:
  py backend/dashboard/manage.py migrate
  py backend/dashboard/manage.py siapkan_akun_uji
  py backend/dashboard/manage.py runserver 0.0.0.0:8000
  py backend/dashboard/manage.py test api
"""
import os
import sys
from pathlib import Path


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'situs.settings')
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
