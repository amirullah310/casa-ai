# CASA-AI: Computer-Assisted Sperm Analysis

CASA-AI menganalisis video mikroskop untuk mendeteksi dan melacak sperma, menghitung kecepatan serta kelurusan geraknya, lalu mengelompokkannya menjadi progresif (PR), non-progresif (NP), dan imotil (IM). Hasil diperiksa analis laboratorium dan disetujui dokter sebelum laporan dirilis ke pasien. Sistem ini adalah alat bantu laboratorium, bukan alat diagnosis.

Aplikasi terdiri atas backend FastAPI (Python), pipeline AI berbasis YOLO11n dan ByteTrack, serta frontend React + Vite.

Dokumen terkait:

- [PROGRESS.md](PROGRESS.md): progres pengembangan dan perubahan dari proposal awal
- [TESTING.md](TESTING.md): hasil pengujian skenario positif, negatif, dan edge case
- [QC.md](QC.md): catatan kendali mutu perhitungan

## Struktur Repositori

- `backend/` : API FastAPI, alur pemeriksaan, autentikasi, dan endpoint analisis.
- `frontend/` : Antarmuka pengguna berbasis React + Vite.
- `train model/` : Skrip pelatihan, pipeline analisis, tracking, dan perhitungan kinematika.
- `tests/` : Pengujian otomatis backend dan pipeline.
- `docs/diagrams/` : Diagram sistem dalam format PNG dan SVG.

## Aset Visual

Paket visual CASA-AI tersedia di [`frontend/public/assets/casa/`](frontend/public/assets/casa/README.md): 19 ilustrasi PNG, 5 background, dan 24 ikon SVG dengan palet teal, lime, dan mint. Sebanyak 17 ilustrasi memiliki latar transparan.

Buka [galeri aset](frontend/public/assets/casa/gallery.html) langsung dari folder, atau akses `/assets/casa/gallery.html` saat frontend berjalan. Galeri menyediakan pencarian, filter kategori, unduh gambar, dan salin URL. [Panduan penggunaan](frontend/public/assets/casa/README.md) memuat contoh React; [prompt lengkap](frontend/public/assets/casa/prompts.json) mencatat pembuatan PNG melalui tool bawaan image_gen.

## Dokumentasi Sistem

### 1. Arsitektur sistem

![Arsitektur sistem CASA-AI](docs/diagrams/1-arsitektur-sistem.png)

Frontend mengirim permintaan ke backend FastAPI dengan token sesi. Backend memeriksa peran pengguna untuk setiap permintaan, lalu meneruskannya ke modul yang sesuai: alur pemeriksaan, analisis video, koreksi deteksi, atau administrasi. Analisis video menjalankan pipeline AI. Data pasien, pemeriksaan, hasil, laporan, dan log audit disimpan di SQLite, sedangkan video sumber, video beranotasi, dan heatmap disimpan sebagai berkas. Draf interpretasi dari LLM bersifat opsional dan hanya aktif jika server dikonfigurasi.

### 2. Pipeline AI

![Pipeline AI CASA-AI](docs/diagrams/2-pipeline-ai.png)

1. **FPS.** Diambil dari metadata video, atau diisi manual oleh analis jika metadata tidak sesuai (misalnya pada video slow motion).
2. **Deteksi.** YOLO11n yang di-fine-tune pada dataset mikroskopis mendeteksi sperma di setiap frame.
3. **Jumlah sel.** Dihitung dari median jumlah deteksi per frame. Angka ini dipakai untuk estimasi konsentrasi.
4. **Pelacakan.** ByteTrack memberi ID yang sama untuk sperma yang sama di frame berikutnya. Untuk setiap ID diambil satu segmen berurutan terpanjang dengan minimal 15 pengamatan.
5. **Konversi.** Koordinat piksel diubah ke mikrometer dengan skala µm/px, dan nomor frame diubah ke detik dengan FPS.
6. **Kinematika.** Dihitung VCL, VSL, LIN, VAP, STR, dan WOB dengan rumus tetap, bukan oleh model AI.
7. **Klasifikasi.** PR jika VCL ≥ 25 µm/s dan LIN ≥ 0,8; IM jika VCL < 5 µm/s; selain itu NP. Ambang ini dapat diatur.
8. **Luaran.** Video beranotasi, heatmap lintasan, dan laporan JSON. Semuanya disimpan bersama snapshot kalibrasi, nama model, dan ambang keyakinan.
9. **Koreksi.** Jika ada deteksi keliru, analis memperbaikinya di editor per frame lalu metrik dihitung ulang sebelum hasil dikirim ke dokter.

### 3. Status pemeriksaan

![Status pemeriksaan](docs/diagrams/3-status-pemeriksaan.png)

Setiap pemeriksaan bergerak dari `REGISTERED` sampai `RELEASED`. Server menolak perpindahan status yang melompati urutan. Dokter dapat mengembalikan hasil ke analis dengan alasan tertulis. Setelah dirilis, laporan tidak dapat diubah. Setiap perpindahan dicatat di log audit beserta pelaku dan waktunya.

### 4. Pembagian peran

![Pembagian peran](docs/diagrams/4-pembagian-peran.png)

| Peran | Tugas |
| --- | --- |
| Front Office | Registrasi pasien dan pemeriksaan, jadwal, cetak label QR dan kartu jadwal |
| Analis | Menerima sampel, mengisi data makroskopis, menjalankan analisis, mengoreksi deteksi, mengirim ke dokter |
| Dokter | Meninjau hasil, menulis interpretasi, menyetujui dengan tanda tangan dan nomor SIP, merilis laporan |
| Pasien | Melihat jadwal dan membuka laporannya sendiri yang sudah dirilis |
| Super Admin | Mengelola akun, preset kalibrasi, log audit, dan dashboard operasional |

Diagram dibuat dari kode Mermaid di [PROGRESS.md](PROGRESS.md). Versi SVG tersedia di folder yang sama untuk dicetak dalam ukuran besar.

## Prasyarat

Pastikan Anda telah menginstal:
- [Node.js](https://nodejs.org/) (versi 16 atau terbaru)
- [Python](https://www.python.org/) (versi 3.8 atau terbaru)
- Git

---

## Cara Menjalankan Proyek

Proyek ini memiliki dua komponen utama yang perlu dijalankan secara terpisah: Backend dan Frontend.

### 1. Menjalankan Backend (FastAPI & Model)

Buka terminal dan navigasi ke direktori root repositori ini.

1. Pindah ke direktori `backend`:
   ```bash
   cd backend
   ```

2. (Opsional namun disarankan) Buat dan aktifkan virtual environment:
   ```bash
   python -m venv venv
   # Di Windows:
   venv\Scripts\activate
   # Di Mac/Linux:
   source venv/bin/activate
   ```

3. Instal dependensi backend:
   ```bash
   pip install -r requirements.txt
   ```

4. Instal dependensi model AI (diperlukan oleh backend untuk inferensi):
   ```bash
   pip install -r "../train model/requirements.txt"
   ```

5. Jalankan server backend FastAPI:
   ```bash
   uvicorn main:app --reload
   ```
   *Backend sekarang berjalan di `http://localhost:8000` (Anda dapat melihat dokumentasi API di `http://localhost:8000/docs`).*

   Variabel lingkungan opsional untuk backend:

   | Variabel | Bawaan | Fungsi |
   | --- | --- | --- |
   | `CORS_ALLOWED_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Alamat frontend yang boleh memanggil API, dipisah koma. Tambahkan alamat IP jaringan jika frontend dibuka dari perangkat lain, misalnya `http://192.168.1.10:5173`. |
   | `MAX_VIDEO_UPLOAD_MB` | `500` | Ukuran maksimum video yang boleh diunggah. File kosong selalu ditolak. |
   | `WAY_API_KEY` | (kosong) | Mengaktifkan draf interpretasi dari LLM untuk dokter. Tanpa nilai ini fitur tersebut nonaktif. |
   | `ANTHROPIC_API_KEY` | (kosong) | Mengaktifkan asisten aplikasi untuk staf. Tanpa nilai ini tombol asisten menampilkan pesan "belum dikonfigurasi". |
   | `ASSISTANT_MODEL` | `claude-haiku-5-5` | Model Claude untuk asisten. |
   | `ASSISTANT_RATE_LIMIT` | `30/3600` | Batas pesan per pengguna: jumlah/detik. Dihitung di memori dan direset saat server dimulai ulang. |

   Variabel dapat ditulis di `backend/.env` (dimuat otomatis saat server mulai, dan diabaikan git). Variabel lingkungan sistem tetap diutamakan. Jangan pernah meng-commit kunci API.

### 2. Menjalankan Frontend (React + Vite)

Buka terminal baru dan navigasi ke direktori root repositori.

1. Pindah ke direktori `frontend`:
   ```bash
   cd frontend
   ```

2. Instal dependensi:
   ```bash
   npm install
   ```

3. Jalankan server pengembangan frontend:
   ```bash
   npm run dev
   ```
   *Aplikasi frontend sekarang berjalan dan dapat diakses melalui browser:*
   - **Halaman Beranda (Home):** `http://localhost:5173/`
   - **Dashboard Medis & Admin:** `http://localhost:5173/dashboard`

4. (Opsional) Salin `frontend/.env.example` menjadi `frontend/.env`, lalu atur:

   | Variabel | Fungsi |
   | --- | --- |
   | `VITE_API_BASE_URL` | Alamat backend (bawaan `http://localhost:8000`). |
   | `VITE_LAB_NAME`, `VITE_LAB_WHATSAPP`, `VITE_LAB_PHONE`, `VITE_LAB_EMAIL`, `VITE_LAB_ADDRESS`, `VITE_LAB_HOURS` | Kontak laboratorium di bagian **Kontak** landing page. Hanya kolom yang diisi yang ditampilkan. Jika semuanya kosong, pengunjung diarahkan ke Front Office. Nomor WhatsApp boleh ditulis `0812...` atau `+62 812...`. |

   Restart `npm run dev` setelah mengubah `.env`, karena nilainya dibaca saat build.

---

## Tentang Model (Train Model)

Untuk menguji model CASA pada data `test` di Windows, jalankan perintah berikut dari folder utama proyek.

```powershell
.\yolo.cmd detect val model="train model/runs/train_sperma_undersampled_cepat2/weights/best.pt" data="train model/dataset/dataset.yaml" split=test
```

Hasil evaluasi ada di `runs/detect/val`. YOLO membuat folder baru untuk pengujian berikutnya dan menampilkan lokasinya di terminal. Bandingkan `val_batch0_labels.jpg` dengan `val_batch0_pred.jpg` untuk melihat kotak label dan prediksi pada gambar yang sama. Bobot dan grafik pelatihan notebook tersimpan di `train model/runs/<nama-pelatihan>/`. Peluncur `yolo.cmd` dan terminal baru VS Code pada workspace CASA memakai konfigurasi YOLO lokal.

Jika Anda ingin melakukan pelatihan ulang atau eksperimen dengan model, buka direktori `train model`. Anda dapat menyesuaikan konfigurasi di dalam file python terkait pelatihan maupun pada `requirements.txt` spesifik AI.

## Catatan Tambahan
Pastikan backend berjalan terlebih dahulu sebelum Anda melakukan request analisis dari frontend agar komunikasi API berjalan lancar.

## Asisten Aplikasi (Claude)

Staf (Front Office, Analis, Dokter, Super Admin) dapat membuka tombol **Tanya asisten** di pojok kanan bawah dashboard untuk bertanya tentang cara memakai aplikasi: langkah kerja, arti parameter kalibrasi, dan arti peringatan. Pasien tidak mendapat akses.

- **Sumber jawaban:** hanya [backend/assistant_knowledge.md](backend/assistant_knowledge.md). Perbarui file ini bila perilaku aplikasi berubah. Asisten tidak membaca database, video, atau hasil pasien, dan tidak dapat mengubah data.
- **Batasan:** asisten diinstruksikan untuk tidak memberi diagnosis, penilaian kesuburan, atau saran terapi, dan mengarahkan pertanyaan klinis ke dokter penanggung jawab.
- **Privasi:** pesan yang memuat pola NIK (16 digit) atau nomor telepon Indonesia ditolak sebelum dikirim, baik di tampilan maupun di server. Penyaring ini sederhana, jadi staf tetap diingatkan untuk tidak menulis identitas pasien.
- **Audit:** setiap pemakaian dicatat sebagai `ASSISTANT_CHAT` beserta model dan jumlah token, tanpa isi pesan.
- **Biaya:** model bawaan Claude Haiku 5.5 ($0,10 per sejuta token masuk, $0,50 per sejuta token keluar). Dokumen pengetahuan di-cache, jadi satu pertanyaan biasanya kurang dari $0,001.
- **Endpoint:** `GET /api/assistant/status`, `POST /api/assistant/chat` dengan body `{"messages": [{"role": "user", "content": "..."}]}` (maksimal 20 pesan, 2000 karakter per pesan).

## Pemeriksaan Kesesuaian Input

Model hanya dilatih pada video semen VISEM-Tracking, sehingga objek lain yang mirip sperma (misalnya bakteri atau debris) dapat ikut terdeteksi. Setiap analisis video membandingkan hasil deteksi dengan data latih dan menandai video yang tidak sesuai:

| Kode | Kondisi |
| --- | --- |
| `OBJECT_SIZE_OUT_OF_RANGE` | Median ukuran kotak deteksi (relatif frame) di luar persentil 1–99 data latih |
| `LOW_DETECTION_CONFIDENCE` | Median keyakinan deteksi di bawah persentil 1 data validasi |
| `NO_SPERM_DETECTED` | Tidak ada sperma terdeteksi di seluruh frame |
| `NO_VALID_TRACKS` | Tidak ada lintasan dengan minimal 15 pengamatan berurutan |
| `PROFILE_UNAVAILABLE` / `PROFILE_MODEL_MISMATCH` | Profil referensi tidak ada atau dibuat untuk bobot model lain |

Pemeriksaan ini **tidak menghapus deteksi dan tidak mengubah angka hasil**. Jika ada peringatan, analis harus memeriksa video beranotasi, lalu mengoreksi deteksi atau mencentang konfirmasi dan menulis catatan (minimal 10 karakter) sebelum hasil dapat dikirim ke dokter. Konfirmasi tercatat di log audit, dan dokter melihat peringatan yang sama saat meninjau. Analisis lama yang dibuat sebelum fitur ini ada tidak ditahan.

Ambang diambil dari `train model/analysis/reference_profile.json`, yang terikat ke checksum `best.pt`. Setelah model dilatih ulang, buat ulang profilnya:

```bash
cd "train model"
python utils/build_reference_profile.py --model runs/<run>/weights/best.pt
```

Batasan: ambang ini menggambarkan data latih, bukan rentang biologis yang tervalidasi klinis, dan belum diuji pada video bakteri atau sampel negatif lain. Untuk memperkuat deteksi, kumpulkan video negatif dari mikroskop laboratorium dan latih ulang model dengan gambar latar atau kelas `non_sperm`.

## Kalibrasi Analisis

Kalibrasi diterapkan setelah deteksi YOLO11n dan pelacakan ByteTrack, bukan untuk mengubah bobot atau melatih ulang model deteksi. Parameter menentukan konversi piksel ke mikrometer, waktu gerak, konsentrasi berdasarkan volume bidang pandang, dan klasifikasi motilitas berbasis aturan.

1. Jalankan backend dan frontend, lalu buka pengaturan kalibrasi di portal publik atau dashboard.
2. Ukur **skala piksel dalam µm/px** menggunakan mikrometer pada konfigurasi optik dan resolusi yang digunakan. Nilai awal `0.8` hanyalah contoh, bukan hasil verifikasi perangkat. Gambar yang di-resize memerlukan penyesuaian skala.
3. Pilih bilik sesuai spesifikasi aktual: Makler 10 µm, Leja 20 µm, Improved Neubauer 100 µm, atau **Custom**. Nilai awal 20 µm berlabel Custom, bukan Makler. Mengubah kedalaman preset secara manual mengalihkan tipe menjadi Custom.
4. Mode FPS **otomatis** memakai metadata video. Gunakan **manual** untuk FPS rekaman aktual bila metadata tidak tepat, misalnya video slow-motion. FPS yang sama digunakan untuk menghitung gerak dan menulis video hasil. Metadata FPS yang tidak tersedia menghasilkan pesan untuk menggunakan mode manual, bukan tebakan diam-diam.
5. Masukkan faktor pengenceran (`1` untuk tanpa pengenceran), ambang kecepatan VCL, ambang kelurusan LIN, dan ambang immotil.
6. Klik **Simpan Konfigurasi ke Server**. Konfigurasi disimpan secara atomik ke `backend/data/calibration.json`, tetap ada setelah reload/restart, dan dimuat oleh kedua halaman. Ini menyimpan parameter aplikasi, **bukan mengirim konfigurasi ke hardware mikroskop**. Perubahan formulir yang belum disimpan hanya berlaku untuk analisis yang dijalankan dari formulir tersebut.

### Perhitungan dan Validasi

- Jarak fisik = jarak piksel × skala (µm/px).
- VCL = panjang lintasan fisik / durasi lintasan; VSL = perpindahan awal–akhir / durasi; LIN = perpindahan / panjang lintasan.
- Kategori progresif memerlukan VCL dan LIN yang memenuhi kedua ambang; kategori immotil memakai ambang VCL tersendiri. VAP, STR, dan WOB tersedia sebagai estimasi eksperimental; ALH dan BCF belum dihitung.
- VAP memakai panjang lintasan setelah dua putaran penghalusan posisi interior dengan tetangga berbobot waktu, dibagi durasi. Posisi awal/akhir tetap. STR = VSL/VAP; WOB = VAP/VCL. Rasio dirata-rata per lintasan dan pembagi nol menghasilkan `null`, bukan nol. Snapshot `analysis_method` mencatat metode dan jumlah putaran; hasil tidak otomatis sebanding dengan CASA vendor lain.
- Volume bidang pandang = lebar piksel × tinggi piksel × skala² × kedalaman bilik. Konsentrasi memakai median deteksi sperma **sebelum** filter tracking pada video, atau jumlah deteksi pada citra, dikalikan faktor pengenceran. Median pecahan (misalnya 28,5) dipertahankan, bukan dibulatkan turun.
- Motilitas memakai satu segmen kontinu terpanjang per ID dengan minimal 15 pengamatan. Celah frame tidak disambung. `summary.motility_denominator` mencatat jumlah ID yang menjadi pembagi PR/NP/IM; `classification_counts` mencatat jumlah tiap kategori. Ini berbeda dari median deteksi per frame dan belum menjamin jumlah sel biologis unik.
- `quality` merekam ID yang diterima/ditolak, ID dengan celah, jumlah frame, dan proporsi deteksi yang mendapat ID. Angka ini membantu memeriksa tracking, bukan ukuran akurasi. Hasil lama harus dianalisis ulang untuk memperoleh metrik baru.
- Hanya deteksi sperma yang dihitung dan dilacak. Bobot model yang tidak memiliki label sperma ditolak.
- Skala, FPS manual, kedalaman, dan ambang progresif harus positif dan terbatas; pengenceran minimal 1; LIN berada pada 0–1; ambang immotil tidak boleh melebihi ambang progresif. Validasi berlaku di frontend dan backend. LIN `0` dan ambang immotil `0` diperbolehkan.
- Respons analisis dan laporan JSON merekam snapshot `calibration` yang benar-benar digunakan, termasuk FPS efektif, sumber FPS, resolusi, skala, bilik, dan ambang. Laporan Markdown video juga memuat snapshot ini. Perubahan konfigurasi berikutnya tidak mengubah hasil lama.
- Video tanpa lintasan yang cukup tidak menyediakan penilaian motilitas (`motility_available: false`); antarmuka menampilkan N/A, bukan menyatakan semua sel immotil.
- Analisis hanya menerima video (.mp4, .m4v, .mov, .avi, .mkv, .webm). Foto ditolak di antarmuka dan server, termasuk foto yang namanya diganti menjadi ekstensi video, karena motilitas memerlukan gerak antarframe.

### API dan CLI

- `GET /api/calibration`: membaca profil tersimpan atau nilai awal jika belum ada profil.
- `PUT /api/calibration`: memvalidasi dan menyimpan profil lengkap. Frontend mengirim seluruh field profil.
- `POST /api/analyze`: memakai profil tersimpan untuk field yang tidak dikirim; field multipart yang dikirim menjadi override untuk analisis tersebut. Request lama yang hanya mengirim `fps` tanpa `fps_mode` diperlakukan sebagai FPS manual.
- Analisis menolak berjalan jika bobot model sperma terlatih tidak tersedia; tidak menggunakan fallback model objek generik.

Contoh pipeline mandiri, dari direktori `train model` (pipeline mandiri memakai argumen/default CLI, bukan otomatis membaca profil server):

```powershell
python pipeline.py --video "../SAMPEL TEST/TEST 1.mp4" --model "runs/train_sperma_undersampled_cepat2/weights/best.pt" --pixel-scale 0.8 --chamber-depth 20 --fps-mode auto
```

**Batas penggunaan:** konfigurasi ini mendukung pengujian teknis lokal. Nilai awal ambang bukan sertifikasi atau jaminan kepatuhan klinis WHO. Akurasi optik, model, dan hasil perlu divalidasi pada perangkat serta data laboratorium sebelum penggunaan klinis. Endpoint API memerlukan login dan memeriksa peran pengguna di server. Tetap gunakan HTTPS dan simpan kredensial di variabel lingkungan jika API dibuka ke internet.
