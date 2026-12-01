# Hasil Pemeriksaan Dasar Prototipe — Minggu 5 (`W05-T04`)

Dokumen ini berisi hasil pemeriksaan aktual urutan fase lampu lalu lintas, interval transisi, kesesuaian tampilan layar OLED, dan kestabilan catu daya pada rangkaian prototipe ESP32.

* **ID Tugas:** `W05-T04` (Bukti pemeriksaan)
* **Tanggal Pemeriksaan:** 1 Desember 2026
* **Pelaksana Perangkat:** Ramdhani
* **Pemeriksa Bukti:** Ikrom Safei
* **Berkas Video Bukti:** `evidence/S03/urutan-lampu.mp4` (durasi 64,69 detik)
* **Berkas Data Tabular (CSV):** `evidence/S03/pemeriksaan-dasar.csv`

## 1. Tabel Hasil Pemeriksaan Aktual

| ID Uji | Fase Diuji | Urutan Lampu Aktual | Konflik Hijau Ganda | Hijau Uji (detik) | Kuning (detik) | Merah Bersama (detik) | Tampilan & Kesesuaian OLED | Kondisi Catu Daya | Status | Temuan / Tindak Lanjut |
|---|---|---|---|---|---|---|---|---|---|---|
| **UJI-W05-01** | Fase A | `HIJAU` (`00:02–00:16`) $\rightarrow$ `KUNING` (`00:17–00:19`) $\rightarrow$ `MERAH BERSAMA` (`00:20`); Fase B & C `MERAH` | Tidak | 15 | 3 | 1 | **Sesuai** (`FASE A`, status lampu, hitung mundur `15` $\rightarrow$ `1 dtk`, `3` $\rightarrow$ `1 dtk`, `1 dtk`, `MODE: STATIS DAS`) | Stabil (suplai USB laptop ke ESP32) | **Lulus** | Tidak ada kendala; transisi dan timer OLED sinkron dengan nyala LED. |
| **UJI-W05-02** | Fase B | `HIJAU` (`00:21–00:35`) $\rightarrow$ `KUNING` (`00:36–00:38`) $\rightarrow$ `MERAH BERSAMA` (`00:39`); Fase A & C `MERAH` | Tidak | 15 | 3 | 1 | **Sesuai** (`FASE B`, status lampu, hitung mundur `15` $\rightarrow$ `1 dtk`, `3` $\rightarrow$ `1 dtk`, `1 dtk`, `MODE: STATIS DAS`) | Stabil (suplai USB laptop ke ESP32) | **Lulus** | Tidak ada kendala; maksimal satu fase hijau menyala. |
| **UJI-W05-03** | Fase C | `HIJAU` (`00:40–00:54`) $\rightarrow$ `KUNING` (`00:55–00:57`) $\rightarrow$ `MERAH BERSAMA` (`00:58`); Fase A & B `MERAH` | Tidak | 15 | 3 | 1 | **Sesuai** (`FASE C`, status lampu, hitung mundur `15` $\rightarrow$ `1 dtk`, `3` $\rightarrow$ `1 dtk`, `1 dtk`, `MODE: STATIS DAS`) | Stabil (suplai USB laptop ke ESP32) | **Lulus** | Tidak ada kendala; seluruh LED menyala terang dan merata. |
| **UJI-W05-04** | Siklus Penuh `A–B–C–A` | Berputar berurutan `A` $\rightarrow$ `B` $\rightarrow$ `C` $\rightarrow$ kembali ke `A` (`00:59–01:04`) tanpa loncat fase | Tidak | 15 | 3 | 1 | **Sinkron penuh** pada seluruh siklus termasuk tampilan `SEMUA MERAH | 1 dtk` | Stabil sepanjang 65 detik rekaman tanpa kedip/reset ESP32 | **Lulus** | Seluruh kriteria pemeriksaan dasar `W05-T04` terpenuhi; siap ditinjau PM (`W05-T05`). |

## 2. Ringkasan Verifikasi Kriteria Minggu 5

1. **Urutan Fase (`A–B–C–A`):** Terpenuhi. Perpindahan berjalan berurutan dari Fase A, Fase B, Fase C, dan kembali ke Fase A secara otomatis.
2. **Pengaman Konflik Hijau:** Terpenuhi. Tidak pernah terjadi dua fase lampu hijau menyala bersamaan di sepanjang siklus pengujian.
3. **Interval Transisi:** Terpenuhi. Lampu kuning menyala tepat selama $3\text{ detik}$ dan fase merah bersama (*all-red*) menyala tepat selama $1\text{ detik}$ di setiap pergantian fase.
4. **Kesesuaian Layar OLED:** Terpenuhi. Informasi fase aktif, status warna lampu, sisa waktu hitung mundur, dan mode operasi pada layar OLED selalu cocok dengan nyala fisik LED.
5. **Kestabilan Catu Daya:** Terpenuhi. ESP32, 9 LED, dan modul OLED beroperasi stabil tanpa gejala *brownout* atau *reset*.