from django.urls import path

from . import views

urlpatterns = [
    path('internal/media/<str:jenis>/<str:camera_id>/<str:nama>/', views.media_upload, name='media-upload'),
    path('instansi/frame-asli/<str:camera_id>/<str:frame_id>.png', views.instansi_frame_asli, name='instansi-frame-asli'),
    path('instansi/frame-deteksi/<str:camera_id>/<str:frame_id>/', views.instansi_frame_deteksi, name='instansi-frame-deteksi'),
    path('instansi/siklus/', views.instansi_siklus, name='instansi-siklus'),
    path('publik/status-lampu/', views.publik_status_lampu, name='publik-status-lampu'),
    path('instansi/status-lampu/', views.instansi_status_lampu, name='instansi-status-lampu'),
    # Publik (tanpa akun, hanya-baca)
    path('publik/kamera/', views.publik_kamera, name='publik-kamera'),
    path('publik/kamera/<str:camera_id>/snapshot.jpg', views.publik_snapshot, name='publik-snapshot'),
    # Autentikasi petugas (sesi + CSRF)
    path('auth/csrf/', views.auth_csrf, name='auth-csrf'),
    path('auth/login/', views.auth_login, name='auth-login'),
    path('auth/logout/', views.auth_logout, name='auth-logout'),
    path('auth/saya/', views.auth_saya, name='auth-saya'),
    # Upload media internal (token rahasia; dipakai backend AI laptop melalui SSH tunnel)
    # Instansi (login petugas)
    path('instansi/kamera/', views.instansi_kamera, name='instansi-kamera'),
    path('instansi/kamera/<str:camera_id>/snapshot.jpg', views.instansi_snapshot, name='instansi-snapshot'),
    path('instansi/pengukuran/<str:measurement_id>/', views.instansi_pengukuran, name='instansi-pengukuran'),
    path('instansi/frame/<str:camera_id>/<str:frame_id>.jpg', views.instansi_frame, name='instansi-frame'),
    path('instansi/rekaman/', views.instansi_rekaman, name='instansi-rekaman'),
    path('instansi/rekaman/<str:camera_id>/<str:nama>', views.instansi_rekaman_berkas, name='instansi-rekaman-berkas'),
]
