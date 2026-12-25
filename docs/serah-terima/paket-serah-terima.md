# Indeks paket serah terima SmartTraffic

Sprint 08 · Minggu 16 · Disusun 24 Desember 2026. Acuan kode [main 54317cc](https://github.com/Nicy24782057/KELOMPOK-10/commit/54317cc88b7de70f1d4b11c37c07ee93d927918a). Commit acuan menjelaskan versi berkas di repo. Versi yang aktif di VPS, laptop dan ESP32 tercatat pada [bukti demo W16](../../evidence/S08/w16-dhani-20261224/README.md). Hasil review teknis T01–T05 siap untuk pengesahan PM.

| Tugas | PIC | Hasil tersedia | Bukti sesi akhir W16 |
| --- | --- | --- | --- |
| [T01](https://github.com/Nicy24782057/KELOMPOK-10/issues/48) | Rizky Bintang Fadillah | [Manifest YOLO](../../models/manifest.csv), [panduan AI](panduan-instalasi.md), [uji CPU W16](../../evidence/S08/w16-t01/README.md) | [Lingkungan Windows/GPU dan konfigurasi efektif](../../evidence/S08/w16-dhani-20261224/lingkungan-ai-w16.json) |
| [T02](https://github.com/Nicy24782057/KELOMPOK-10/issues/47) | Putu Radit Ardika | [Konfigurasi kendali](../../configs/control.json), [layanan Compose](../../infra/compose.yaml), [instalasi](panduan-instalasi.md), [operasi](panduan-operasi.md), [gangguan](penanganan-gangguan.md) | [Status VPS/TLS](../../evidence/S08/w16-dhani-20261224/vps-sesudah.txt) dan [korelasi kartu C dengan status ESP32](../../evidence/S08/w16-dhani-20261224/README.md) |
| [T03](https://github.com/Nicy24782057/KELOMPOK-10/issues/50) | Ahmad Ramdhani | [Firmware](../../firmware/esp32/traffic_light_esp32/traffic_light_esp32.ino), [pin dan skema](../perangkat/perakitan.md), [uji fisik W15](../../evidence/S07/w15-dhani-20261223/README.md) | [Hash sketch](../../evidence/S08/w16-dhani-20261224/firmware-checkout.png), [foto](../../evidence/S08/prototipe-final.jpg) dan [demo](../../evidence/S08/demonstrasi-final.mp4) |
| [T04](https://github.com/Nicy24782057/KELOMPOK-10/issues/49) | Ikrom Safei | [Laporan akhir Word](../laporan/laporan-akhir.docx), [rekap pengujian](../pengujian/hasil-versi-akhir-w16.md), [README](../../README.md), indeks ini | [Rekap dan identitas versi sesi W16](../../evidence/S08/w16-dhani-20261224/README.md) |
| [T05](https://github.com/Nicy24782057/KELOMPOK-10/issues/49) | Ikrom Safei | [Panduan maintenance](panduan-maintenance.md), [template log CSV](template-log-maintenance.csv) | Gunakan format ini untuk mencatat pemeriksaan teknis saat pemeliharaan dijalankan |

## Versi dan bukti yang sudah tercatat

| Komponen | Acuan versi |
| --- | --- |
| Model | YOLO11s, bobot sesuai SHA-256 di manifest. `imgsz=1280`, `conf=0.25` sebagai acuan, `0.15` kandidat W15 |
| Sumber dan ROI | Tiga MP4 lokal saat uji fisik W15 dan W16. Profil `configs/cameras.s05-integrasi.json`. A 18 m/1 lajur, B 36 m/2 lajur, C 30 m/2 lajur |
| Kendali dan perangkat | `s05-replay-draft-v4`, pemicu 5 detik, target trigger–ACK 3.000 ms, cadangan 30 detik per fase |
| Infrastruktur | Windows untuk AI dan kendali. ESP32 untuk lampu dan OLED. VPS Ubuntu untuk MQTT dan dashboard/pencatatan |
| Versi saat demo W16 | Laptop `308f8bb`, VPS `8ced1a1` dengan perubahan lokal tercatat, ESP32 `s05-replay-draft-v4`. [Metadata run](../../evidence/S08/w16-dhani-20261224/run.json) |

Konfigurasi kendali di GitHub masih `draft_unverified` dengan `runtime_enabled=false`. Nilai pada laporan berlaku untuk demonstrasi prototipe dan hasil uji yang disebutkan.

## Hash berkas acuan

SHA-256 berikut berasal dari berkas di GitHub. Pada Windows, konversi CRLF dapat mengubah hash teks. Catat hash berkas kerja atau cocokkan hash setelah normalisasi akhir baris.

| Berkas | SHA-256 |
| --- | --- |
| `configs/control.json` | `af51b848aa6e4af45ecb5e51cfce8479ca971321c70af7d4dd87d25d122040c1` |
| `configs/cameras.s05-integrasi.json` | `79d7e6b56289865c1bb10cf2091eb2983c4c47fc8d072e49c7b9f959ff66eb67` |
| `firmware/esp32/traffic_light_esp32/traffic_light_esp32.ino` | `b97902694291250ebcab8a971df1e677ad4d1676da51ce5b0b24e596d3ccfa12` |

## Checklist penerimaan PM — W16-T06

**PIC pemeriksaan** Nicy Putra Pratama  
**Commit paket teknis yang diperiksa** [`bed69a8`](https://github.com/Nicy24782057/KELOMPOK-10/commit/bed69a8b6708c6dff134559dd7a68e30b95811e6)

### Hasil pemeriksaan teknis

- [x] T01 — Modul AI, manifest, panduan, dan profil aktual Windows/GPU tersedia.
- [x] T02 — Panduan server, pemeriksaan MQTT/TLS, prosedur pencadangan dan pemulihan, serta bukti layanan sesi demo tersedia.
- [x] T03 — Firmware, panduan perangkat, foto, dan demonstrasi mode adaptif, cadangan, serta pemulihan tersedia.
- [x] T04 — Laporan akhir, rekap pengujian, panduan gabungan, README repositori, dan indeks paket tersedia.
- [x] T05 — Panduan maintenance 12 bulan dan format log pemeriksaan tersedia.
- [x] Laporan dan bukti sesuai dengan alur yang diuji pada laptop Windows, VPS Ubuntu, dan ESP32. Status parameter prototipe dan keterbatasan akurasi tercatat.

### Pengesahan dan serah terima

- [ ] Nicy mengesahkan hasil pemeriksaan dan rekomendasi Done T01–T05. [Review PM W16](../../evidence/S08/README.md)
- [ ] Penerima telah diberi penjelasan tentang batas penggunaan prototipe, cakupan maintenance, dan alur penanganan gangguan.
- [ ] Tanggal, pihak yang hadir, serta keputusan penerimaan aktual sudah dicatat pada [berita acara](berita-acara.md).
- [ ] URL commit pelaporan W16 sudah dicatat pada [kartu W16-T06 #46](https://github.com/Nicy24782057/KELOMPOK-10/issues/46).
