"""Buat grup petugas dan satu akun uji petugas instansi (S05-W11-T07).

  py backend/dashboard/manage.py siapkan_akun_uji                  # password acak, dicetak sekali
  py backend/dashboard/manage.py siapkan_akun_uji --password-env DASHBOARD_AKUN_UJI_PASSWORD
  py backend/dashboard/manage.py siapkan_akun_uji --reset          # ganti password akun yang ada

Password tidak pernah disimpan di repositori. Akun hanya untuk uji lokal.
"""
import os
import secrets

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Buat grup petugas_instansi dan akun uji petugas.'

    def add_arguments(self, parser):
        parser.add_argument('--username', default='petugas_uji')
        parser.add_argument('--password-env', help='Nama variabel lingkungan berisi password.')
        parser.add_argument('--reset', action='store_true', help='Ganti password bila akun sudah ada.')

    def handle(self, *args, username, password_env, reset, **opts):
        grup, _ = Group.objects.get_or_create(name=settings.DASHBOARD['grup_petugas'])
        User = get_user_model()
        user = User.objects.filter(username=username).first()
        if user and not reset:
            user.groups.add(grup)
            self.stdout.write(f'Akun {username} sudah ada dan berada di grup {grup.name}; '
                              'password tidak diubah (pakai --reset untuk mengganti).')
            return

        acak = False
        if password_env:
            password = os.environ.get(password_env, '')
            if not password:
                raise CommandError(f'Variabel {password_env} kosong.')
        else:
            password, acak = secrets.token_urlsafe(12), True
        user = user or User(username=username)
        validate_password(password, user)
        user.set_password(password)
        user.is_active = True
        user.is_staff = False
        user.is_superuser = False
        user.save()
        user.groups.add(grup)
        self.stdout.write(self.style.SUCCESS(f'Akun {username} siap di grup {grup.name}.'))
        if acak:
            self.stdout.write(f'Password (dicetak sekali, simpan di tempat aman): {password}')
