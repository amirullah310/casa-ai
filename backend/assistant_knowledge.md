# Pengetahuan Asisten CASA-AI

Dokumen ini adalah satu-satunya sumber fakta asisten tentang aplikasi CASA-AI. Isinya diringkas dari README, teks bantuan parameter, dan aturan validasi di server. Perbarui dokumen ini bila perilaku aplikasi berubah.

## Tentang aplikasi

CASA-AI (Computer-Assisted Sperm Analysis) membantu laboratorium menganalisis video mikroskop sampel semen: mendeteksi sperma dengan model YOLO11n, melacak lintasannya dengan ByteTrack, menghitung metrik gerak, lalu menyiapkan laporan yang ditinjau analis dan disetujui dokter penanggung jawab. Aplikasi ini alat bantu laboratorium, bukan alat diagnosis. Hasil hanya sah setelah disetujui dan dirilis dokter.

## Peran pengguna

| Peran | Tugas | Batasan |
| --- | --- | --- |
| Front Office | Registrasi pasien dan pemeriksaan, jadwal, cetak label QR dan kartu jadwal | Tidak dapat mengubah atau merilis hasil medis |
| Analis (ATLM) | Menerima sampel, mengisi data makroskopis, mengunggah video, menjalankan analisis, mengoreksi deteksi, mengirim hasil ke dokter | Tidak dapat merilis laporan |
| Dokter | Meninjau hasil, menulis interpretasi klinis, menyetujui dengan tanda tangan dan nomor SIP, mengembalikan kasus untuk koreksi, merilis laporan | — |
| Pasien | Melihat jadwal dan membuka laporannya sendiri yang sudah dirilis | Tidak melihat video mentah atau data analisis internal |
| Super Admin | Mengelola akun dan peran, preset kalibrasi, log audit, dashboard operasional | Tidak otomatis berhak mengubah atau menandatangani hasil klinis |

Hak akses diperiksa di server, bukan hanya disembunyikan di tampilan.

## Alur kerja dan status pemeriksaan

1. **REGISTERED**: Front Office membuat pemeriksaan. Data: nomor rekam medis (jika pasien lama), nama, tanggal lahir, telepon, email portal pasien, jadwal pengambilan sampel, dan data pantang. Jenis kelamin otomatis laki-laki. Jadwal ganda pada hari yang sama hanya bisa dipaksa dengan alasan tertulis, yang tercatat di log audit.
2. **IN_PROGRESS**: analis mengambil sampel dari antrean, mengisi data makroskopis, mengunggah video, menjalankan analisis, dan memeriksa hasil.
3. **PENDING_REVIEW**: analis mengirim revisi hasil tertentu ke dokter. Revisi itu dibekukan.
4. **APPROVED & SIGNED**: dokter menyetujui dan menandatangani.
5. **RELEASED**: laporan dirilis dan tidak dapat diubah lagi. Koreksi setelah rilis harus melalui amandemen atau versi baru.

Dokter dapat mengembalikan kasus dengan alasan tertulis (status **RETURNED_FOR_CORRECTION**), lalu kasus kembali ke antrean analis. Server menolak perpindahan status yang melompati urutan. Setiap perpindahan tercatat di log audit beserta pelaku dan waktunya.

**Pantang (abstinensia):** lama pantang yang diterima 48–168 jam (2–7 hari), dengan bawaan 72 jam. Pemeriksaan baru boleh dilakukan setelah waktu mulai pantang ditambah lama pantang terlewati.

## Data makroskopis (diisi analis)

| Field | Isian | Batas yang diterima server |
| --- | --- | --- |
| Volume (mL) | Volume ejakulat yang diukur | Lebih dari 0 sampai 20 |
| Waktu likuefaksi (menit) | Waktu sampai semen mencair | 0–180 |
| Viskositas | Normal, meningkat, atau menurun | Pilihan tetap |
| pH | Hasil kertas atau meter pH | 0–14 |
| Penampakan | Misalnya warna atau kekeruhan | Maksimal 100 karakter |
| Catatan makroskopis | Pengamatan lain | Maksimal 1000 karakter |

Semua field boleh dikosongkan bila tidak diukur. Jangan mengisi angka perkiraan sebagai hasil ukur.

## Unggah media

- Hanya **video** yang diterima: .mp4, .m4v, .mov, .avi, .mkv, .webm. Foto ditolak di tampilan dan di server, karena motilitas memerlukan gerak antarframe.
- File kosong ditolak. Ukuran maksimum diatur server (bawaan 500 MB).
- Video asli disimpan beserta checksum SHA-256 agar hasil dapat ditelusuri.

## Kalibrasi

Kalibrasi diterapkan setelah deteksi dan pelacakan. Kalibrasi tidak melatih ulang model dan tidak mengirim pengaturan ke mikroskop. Snapshot kalibrasi yang dipakai disimpan bersama setiap hasil, sehingga perubahan berikutnya tidak mengubah hasil lama.

- **Skala piksel (µm/px)**: panjang sebenarnya dibagi jumlah piksel. Contoh: garis 100 µm menempati 125 piksel, jadi 100 ÷ 125 = 0,8 µm/px. Nilai awal 0,8 hanyalah contoh, bukan hasil pengukuran perangkat. Ukur ulang dengan mikrometer objek bila optik atau resolusi berubah.
- **Tipe dan kedalaman bilik (µm)**: preset Makler 10 µm, Leja 20 µm, Improved Neubauer 100 µm, atau Custom. Mengubah kedalaman preset membuat tipe menjadi Custom. Bilik dua kali lebih dalam menghasilkan estimasi konsentrasi setengahnya.
- **Sumber FPS**: Otomatis membaca metadata video. Pilih Manual bila metadata salah, misalnya pada video slow-motion. FPS dua kali lebih tinggi menggandakan kecepatan yang dihitung.
- **Faktor pengenceran**: volume total campuran dibagi volume sampel asli, minimal 1. Contoh: 1 bagian sampel + 4 bagian pengencer menghasilkan faktor 5.
- **Confidence threshold**: skor minimum agar objek diterima sebagai deteksi (lebih dari 0 sampai 1), diatur per analisis. Ini bukan persentase akurasi.
- **Simpan Konfigurasi ke Server** menyimpan profil (hanya Super Admin yang dapat mengubah profil tersimpan). **Reset Default** hanya mengubah formulir.

## Metrik dan klasifikasi

- **VCL**: panjang lintasan ÷ durasi. **VSL**: perpindahan awal–akhir ÷ durasi. **LIN** = VSL/VCL (0–1).
- **VAP, STR = VSL/VAP, WOB = VAP/VCL**: estimasi eksperimental dari lintasan yang diperhalus. **ALH dan BCF belum dihitung.**
- **Klasifikasi bawaan** (dapat diatur, belum divalidasi klinis): PR bila VCL ≥ 25 µm/s dan LIN ≥ 0,8; IM bila VCL < 5 µm/s; selain itu NP.
- Motilitas memakai satu segmen lintasan kontinu terpanjang per ID dengan **minimal 15 pengamatan**. Persentase PR/NP/IM dihitung dari jumlah ID lintasan valid.
- **Jumlah untuk konsentrasi**: median jumlah deteksi per frame.
- **Konsentrasi (juta/mL)**: jumlah ÷ volume bidang pandang (lebar × tinggi piksel × skala² × kedalaman bilik) × faktor pengenceran. Rumus ini masih perlu ditinjau ahli domain.
- Metrik yang tidak dapat dihitung ditampilkan "tidak tersedia", tidak diganti nol.

## Pemeriksaan kesesuaian input (peringatan)

Model hanya dilatih dengan video VISEM-Tracking, sehingga bakteri atau debris bisa ikut terdeteksi. Peringatan yang mungkin muncul:

| Kode | Arti | Yang perlu dilakukan analis |
| --- | --- | --- |
| OBJECT_SIZE_OUT_OF_RANGE | Ukuran objek terdeteksi berbeda jauh dari data latih | Periksa video beranotasi; pastikan objek benar sperma dan perbesaran sesuai |
| LOW_DETECTION_CONFIDENCE | Keyakinan deteksi rendah | Periksa fokus, pencahayaan, dan kualitas video |
| NO_SPERM_DETECTED | Tidak ada sperma terdeteksi | Periksa apakah video benar sampel semen dan fokus tepat |
| NO_VALID_TRACKS | Tidak ada lintasan ≥ 15 pengamatan | Rekam lebih lama atau lebih stabil; motilitas tidak dapat dinilai |
| PROFILE_UNAVAILABLE / PROFILE_MODEL_MISMATCH | Profil referensi tidak ada atau tidak cocok dengan model | Hubungi Super Admin untuk membuat ulang profil |

Peringatan tidak mengubah angka. Jika ada peringatan, analis harus mengoreksi deteksi atau mencentang konfirmasi dengan catatan minimal 10 karakter sebelum hasil dapat dikirim. Konfirmasi tercatat di log audit dan terlihat oleh dokter.

## Koreksi deteksi

Analis dapat membuka editor deteksi per frame untuk menghapus deteksi keliru atau menambah yang terlewat. Metrik dihitung ulang dan setiap koreksi tercatat di log audit.

## Hal yang belum tersedia atau masih perlu verifikasi

- Analisis gabungan beberapa bidang pandang (multi-video) belum tersedia.
- Ambang klasifikasi dan rumus konsentrasi adalah prototipe dan belum divalidasi klinis.
- Nilai rujukan WHO belum ditautkan ke edisi manual tertentu di aplikasi.
