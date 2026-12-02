<div align="center">

# 🔬 CASA-AI

**Computer-Assisted Sperm Analysis berbasis AI**

Menganalisis video mikroskop semen secara otomatis: mendeteksi dan melacak sperma, menghitung kecepatan geraknya, lalu menyusun laporan pemeriksaan yang ditinjau analis dan disetujui dokter.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite-8-646CFF?logo=vite&logoColor=white)
![YOLO11n](https://img.shields.io/badge/YOLO11n-Ultralytics-111F68)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)

</div>

> [!IMPORTANT]
> CASA-AI adalah **alat bantu laboratorium, bukan alat diagnosis**. Ambang klasifikasi dan rumus konsentrasi adalah nilai prototipe yang dapat diatur, belum divalidasi secara klinis, dan bukan standar WHO. Setiap hasil wajib ditinjau analis dan disetujui dokter penanggung jawab.

---

## Daftar Isi

- [Fitur Utama](#-fitur-utama)
- [Cara Kerja](#-cara-kerja)
- [Alur Pemeriksaan dan Peran](#-alur-pemeriksaan-dan-peran)
- [Teknologi](#-teknologi)
- [Hasil Model](#-hasil-model)
- [Memulai](#-memulai)
- [Konfigurasi](#%EF%B8%8F-konfigurasi)
- [Pengujian](#-pengujian)
- [Struktur Proyek](#-struktur-proyek)
- [Dokumentasi Lanjutan](#-dokumentasi-lanjutan)
- [Batasan](#%EF%B8%8F-batasan)
- [Pembuat](#-pembuat)

## ✨ Fitur Utama

- **Deteksi dan pelacakan otomatis**: YOLO11n mendeteksi sperma di setiap frame, lalu ByteTrack mengikuti gerak tiap sperma antarframe.
- **Analisis motilitas**: menghitung VCL, VSL, LIN, VAP, STR, dan WOB, lalu mengelompokkan sperma menjadi progresif (PR), non-progresif (NP), dan imotil (IM).
- **Estimasi konsentrasi**: memakai skala µm/px, kedalaman bilik hitung, dan faktor pengenceran yang tercatat bersama setiap hasil.
- **Kalibrasi tersimpan**: setiap hasil menyimpan snapshot kalibrasi dan versi model, sehingga hasil lama tetap bisa ditelusuri walau pengaturan berubah.
- **Koreksi oleh analis**: editor per frame untuk menghapus atau menambah deteksi yang keliru, lalu metrik dihitung ulang.
- **Pemeriksaan kesesuaian input**: memberi peringatan jika video tidak mirip data latih, misalnya ukuran objek janggal atau keyakinan deteksi rendah.
- **Alur kerja lima peran**: Front Office, Analis, Dokter, Pasien, dan Super Admin, dengan hak akses yang diperiksa di server.
- **Laporan PDF dan log audit**: laporan yang sudah dirilis tidak dapat diubah, dan setiap perubahan status tercatat beserta pelaku dan waktunya.
- **Asisten aplikasi (opsional)**: staf dapat bertanya cara memakai aplikasi lewat Claude, tanpa akses ke data pasien.

## 🧠 Cara Kerja

![Arsitektur sistem](docs/diagrams/1-arsitektur-sistem.png)

Frontend React mengirim permintaan ke backend FastAPI. Backend memeriksa peran pengguna, lalu menjalankan pipeline analisis:

![Pipeline AI](docs/diagrams/2-pipeline-ai.png)

1. **Deteksi**: YOLO11n menemukan sperma di setiap frame video.
2. **Pelacakan**: ByteTrack memberi ID yang sama untuk sperma yang sama. Lintasan yang lebih pendek dari 15 pengamatan diabaikan.
3. **Konversi satuan**: posisi piksel diubah ke mikrometer (µm/px), dan nomor frame diubah ke detik (FPS).
4. **Kinematika**: kecepatan dan kelurusan gerak dihitung dengan rumus tetap, bukan oleh model AI.
5. **Klasifikasi**: PR, NP, atau IM berdasarkan ambang yang dapat diatur.
6. **Luaran**: video beranotasi, heatmap lintasan, dan laporan JSON.

Rincian rumus dan langkah tiap tahap ada di [docs/TEKNIS.md](docs/TEKNIS.md).

## 👥 Alur Pemeriksaan dan Peran

![Status pemeriksaan](docs/diagrams/3-status-pemeriksaan.png)

Setiap pemeriksaan bergerak dari `REGISTERED` → `IN_PROGRESS` → `PENDING_REVIEW` → `APPROVED` → `RELEASED`. Server menolak perpindahan status yang melompati urutan, dan dokter dapat mengembalikan hasil ke analis dengan alasan tertulis.

| Peran | Tugas |
| --- | --- |
| **Front Office** | Registrasi pasien dan pemeriksaan, jadwal, cetak label QR |
| **Analis** | Menerima sampel, mengisi data makroskopis, menjalankan analisis, mengoreksi deteksi, mengirim ke dokter |
| **Dokter** | Meninjau hasil, menulis interpretasi, menyetujui dengan tanda tangan, merilis laporan |
| **Pasien** | Melihat jadwal dan laporannya sendiri yang sudah dirilis |
| **Super Admin** | Mengelola akun, preset kalibrasi, log audit, dan dashboard operasional |

## 🛠 Teknologi

| Bagian | Teknologi |
| --- | --- |
| Backend | Python 3.12, FastAPI, Uvicorn, Pydantic, SQLite, ReportLab |
| AI | Ultralytics YOLO11n, ByteTrack, PyTorch, OpenCV |
| Frontend | React 19, Vite 8, Tailwind CSS 4, React Router, Three.js, Fabric.js |
| Lainnya | Anthropic Claude API (opsional, untuk asisten aplikasi) |

## 📊 Hasil Model

Model dilatih pada dataset [VISEM-Tracking](https://www.kaggle.com/datasets/vlbthambawita/visemtracking) (lisensi CC BY 4.0; 15.440 gambar train, 1.929 valid, 1.932 test).

| Metrik validasi (epoch 50) | Nilai |
| --- | --- |
| Precision | 0,985 |
| Recall | 0,974 |
| mAP50 | 0,990 |
| mAP50-95 | 0,878 |

> [!NOTE]
> Data dibagi per frame secara acak, bukan per video. Frame dari video yang sama bisa masuk ke train dan valid sekaligus, sehingga angka di atas kemungkinan lebih tinggi daripada kinerja pada video baru.

## 🚀 Memulai

### Prasyarat

- [Python 3.12](https://www.python.org/)
- [Node.js](https://nodejs.org/) 20.19 atau lebih baru
- Git

### 1. Clone repositori

```bash
git clone https://github.com/amirullah310/casa-ai.git
cd casa-ai
```

### 2. Siapkan backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS / Linux

pip install -r requirements.txt
pip install -r "../train model/requirements.txt"
```

### 3. Buat database

Database tidak disertakan di repositori. Buat database baru dan isi akun demo dari folder `backend`:

```bash
python -m database.db_connection init
python -m database.seeds.seed_data
```

Jawab `y` saat ditanya. Di Windows, jika muncul galat `'charmap' codec can't encode character`, aktifkan mode UTF-8 terlebih dahulu dengan `set PYTHONUTF8=1` (CMD) atau `$env:PYTHONUTF8=1` (PowerShell), lalu ulangi perintah seed.

### 4. Siapkan bobot model

File bobot model (`best.pt`, 5,5 MB) tidak disimpan di dalam kode, tetapi tersedia di [GitHub Releases](https://github.com/amirullah310/casa-ai/releases/tag/model-v1.0). Tanpa file ini, analisis video akan menolak berjalan.

Unduh [`best.pt`](https://github.com/amirullah310/casa-ai/releases/download/model-v1.0/best.pt), lalu letakkan di:

```
train model/runs/train_sperma_undersampled_cepat2/weights/best.pt
```

Atau unduh langsung dengan [GitHub CLI](https://cli.github.com/) dari folder utama repositori:

```bash
gh release download model-v1.0 -R amirullah310/casa-ai -p best.pt -D "train model/runs/train_sperma_undersampled_cepat2/weights"
```

SHA-256: `acdd1ebce4d4f1b61279843ff5dc7435718956ed7e40f6ba481c5deeda310588`. Checksum ini sama dengan yang tercatat di profil referensi, jadi tidak perlu langkah tambahan.

Jika melatih model sendiri dengan notebook [`train model/train.ipynb`](train%20model/train.ipynb), buat ulang profil referensi untuk pemeriksaan kesesuaian input:

```bash
cd "train model"
python utils/build_reference_profile.py --model runs/<nama-run>/weights/best.pt
```

### 5. Siapkan frontend

```bash
cd frontend
npm install
```

### 6. Jalankan aplikasi

**Cara cepat (Windows):** klik dua kali `run-all.bat` di folder utama. Backend dan frontend akan terbuka di dua jendela terpisah.

**Cara manual:** jalankan di dua terminal berbeda.

```bash
# Terminal 1, dari folder backend
uvicorn main:app --reload

# Terminal 2, dari folder frontend
npm run dev
```

| Alamat | Isi |
| --- | --- |
| http://localhost:5173 | Landing page |
| http://localhost:5173/dashboard | Dashboard per peran |
| http://localhost:8000/docs | Dokumentasi API (Swagger) |

### Akun demo

Akun berikut dibuat oleh perintah seed dan **hanya untuk pengembangan lokal**. Jangan dipakai di server publik.

| Peran | Email | Password |
| --- | --- | --- |
| Super Admin | `admin@casa-ai.local` | `admin123` |
| Front Office | `frontoffice@casa-ai.local` | `front123` |
| Analis | `analyst@casa-ai.local` | `analyst123` |
| Dokter | `physician@casa-ai.local` | `doctor123` |
| Pasien | `patient@casa-ai.local` | `patient123` |

## ⚙️ Konfigurasi

### Backend (`backend/.env`)

Semua variabel bersifat opsional. File `.env` dimuat otomatis dan diabaikan oleh git.

| Variabel | Bawaan | Fungsi |
| --- | --- | --- |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Alamat frontend yang boleh memanggil API, dipisah koma |
| `MAX_VIDEO_UPLOAD_MB` | `500` | Ukuran maksimum video yang boleh diunggah |
| `WAY_API_KEY` | (kosong) | Mengaktifkan draf interpretasi dari LLM untuk dokter |
| `ANTHROPIC_API_KEY` | (kosong) | Mengaktifkan asisten aplikasi untuk staf |
| `ASSISTANT_MODEL` | `claude-haiku-5-5` | Model Claude untuk asisten |
| `ASSISTANT_RATE_LIMIT` | `30/3600` | Batas pesan per pengguna (jumlah/detik) |

### Frontend (`frontend/.env`)

Salin `frontend/.env.example` menjadi `frontend/.env`, lalu restart `npm run dev` setelah mengubahnya.

| Variabel | Fungsi |
| --- | --- |
| `VITE_API_BASE_URL` | Alamat backend (bawaan `http://localhost:8000`) |
| `VITE_LAB_NAME`, `VITE_LAB_WHATSAPP`, `VITE_LAB_PHONE`, `VITE_LAB_EMAIL`, `VITE_LAB_ADDRESS`, `VITE_LAB_HOURS` | Kontak laboratorium di landing page. Hanya yang diisi yang ditampilkan |

> [!CAUTION]
> Jangan pernah meng-commit kunci API atau file `.env`.

## 🧪 Pengujian

```bash
# Tes backend (dari folder utama)
python -m unittest discover -s tests -p "test_*.py"

# Tes unit frontend
cd frontend
node --test src/*.test.js
```

Tes backend memakai database dan folder sementara, sehingga data lokal tidak tersentuh. Hasil pengujian lengkap (skenario positif, negatif, dan edge case) ada di [TESTING.md](TESTING.md).

## 📁 Struktur Proyek

```
casa-ai/
├── backend/            # API FastAPI: autentikasi, pemeriksaan, review, laporan, admin
│   └── database/       # Skema SQLite, model data, dan seed akun demo
├── frontend/           # Aplikasi React + Vite: landing page dan dashboard per peran
├── train model/        # Pelatihan YOLO, pelacakan, kinematika, dan pipeline analisis
├── tests/              # Tes otomatis backend dan smoke test
├── docs/               # Diagram sistem dan dokumentasi teknis
├── run-all.bat         # Menjalankan backend dan frontend sekaligus (Windows)
└── yolo.cmd            # Peluncur YOLO dengan konfigurasi lokal
```

## 📚 Dokumentasi Lanjutan

| Dokumen | Isi |
| --- | --- |
| [docs/TEKNIS.md](docs/TEKNIS.md) | Pipeline AI, kalibrasi, rumus perhitungan, pemeriksaan input, asisten, API dan CLI |
| [PROGRESS.md](PROGRESS.md) | Progres pengembangan dan perubahan dari proposal awal |
| [TESTING.md](TESTING.md) | Hasil pengujian |
| [QC.md](QC.md) | Catatan kendali mutu perhitungan |
| [PRD.md](PRD.md) | Kebutuhan produk |
| [backend/database/README.md](backend/database/README.md) | Struktur dan penggunaan database |

## ⚠️ Batasan

- Ambang klasifikasi PR/NP/IM dan rumus konsentrasi belum divalidasi secara klinis.
- Model hanya dilatih pada VISEM-Tracking. Objek mirip sperma seperti bakteri atau debris dapat ikut terdeteksi.
- Parameter ALH dan BCF belum dihitung.
- Akurasi optik, model, dan hasil perlu divalidasi pada perangkat dan data laboratorium sebelum dipakai secara klinis.
- Jika API dibuka ke internet, gunakan HTTPS dan simpan kredensial di variabel lingkungan.

## 👤 Pembuat

Dibuat oleh **Amirullah** ([@amirullah310](https://github.com/amirullah310)).
