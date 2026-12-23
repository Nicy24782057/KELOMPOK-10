# Pemeriksaan pencatatan A giliran 667 dan 670

Kueri baca-saja `asli-sebelum-pivot.flux` memeriksa field mentah pada waktu kejadian 23 Desember 2026. Jalankan dari laptop dengan alias SSH tim dan simpan hasil apa adanya. Tidak perlu mengulang satu putaran A–B–C untuk melakukan pengecekan ini.

```powershell
Get-Content .\evidence\S07\w15-dhani-20261223\cek\asli-sebelum-pivot.flux -Raw |
    ssh -T smarttraffic-vps 'docker exec -i kelompok10-influxdb influx query --org kelompok-10 --raw --file /dev/stdin' |
    Set-Content -Encoding UTF8 .\evidence\S07\w15-dhani-20261223\cek\hasil-sebelum-pivot.csv
```

Cocokkan `event_id`, `turn_id`, dan `_time` sebelum membaca ID rencana atau pengukuran.

| Giliran | Waktu awal hijau UTC | Acuan yang perlu dicocokkan |
| --- | --- | --- |
| 667 | 15:07:16.425 | Mode statis dan 30 detik. Ekspor W15 mengaitkan ID milik giliran 670 pada peristiwa ini. |
| 670 | 15:09:07.471 | Mode adaptif dan 14 detik. JSONL backend memuat `plan-boot-3f6e39076a77-670` serta `dcada68a2e4b4e9ca1df412d9a655b7a`. Kedua ID kosong di baris awal hijau pada ekspor Influx. |

Jika field mentah selaras dengan JSONL backend, bandingkan ulang kueri pivot dan proses ekspornya. Jika perbedaan sudah ada di field mentah, telusuri flow Node-RED aktif dari penerimaan status sampai penulisan point. Simpan salinan payload MQTT pada uji singkat berikutnya untuk menentukan titik perubahan ID. Pertahankan ekspor asli sebagai bukti.
