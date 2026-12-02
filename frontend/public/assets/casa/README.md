# Paket aset visual CASA-AI

48 aset yang mengikuti identitas teal, lime, mint, dan putih CASA-AI. Buka [galeri lokal](gallery.html) untuk melihat, mencari, mengunduh, atau menyalin URL setiap aset. Galeri dapat dibuka langsung dari folder, tanpa server.

Saat frontend berjalan, galeri tersedia di `/assets/casa/gallery.html`.

| Folder | Jumlah | Penggunaan |
| --- | ---: | --- |
| `heroes/` | 2 | Laboratorium dan kolaborasi tim |
| `backgrounds/` | 5 | Landing, login, dashboard terang/gelap, banner |
| `workflow/` | 8 | Jadwal, sampel, mikroskop, upload, tracking, kalibrasi, koreksi, persetujuan |
| `roles/` | 5 | Front office, analis, dokter, pasien, administrator |
| `empty-states/` | 4 | Sampel, laporan, jadwal, dan pencarian kosong |
| `icons/` | 24 | Ikon antarmuka SVG berukuran dasar 64 × 64 |

24 gambar PNG dibuat dengan tool bawaan **image_gen**. Ilustrasi workflow, peran, dan empty state menggunakan alpha transparan; hero dan background memiliki latar penuh. Semua PNG disimpan sebagai hasil asli. 24 ikon SVG digambar sebagai aset vektor native agar tetap tajam pada ukuran kecil. Logo proyek tetap menggunakan aset logo yang sudah tersedia.

## Memakai di React

File dalam `public` dapat dipakai langsung melalui URL. Contoh memakai base URL Vite agar tetap bekerja ketika aplikasi ditempatkan di subfolder:

```jsx
const assetBase = `${import.meta.env.BASE_URL}assets/casa/`;

<img
  src={`${assetBase}workflow/workflow-microscope.png`}
  alt="Mikroskop dan kamera untuk perekaman video"
  width={1254}
  height={1254}
  loading="lazy"
  decoding="async"
  style={{ width: 'min(100%, 320px)', height: 'auto' }}
/>
```

Untuk hero yang terlihat sejak halaman dibuka, gunakan `loading="eager"` dan `fetchPriority="high"`. Muat hanya aset yang dibutuhkan halaman; jangan memasukkan seluruh koleksi ke satu halaman aplikasi.

Ikon dan gambar yang hanya dekoratif memakai `alt=""`. Bila dipakai sebagai satu-satunya isi tombol, berikan `aria-label` pada tombolnya.

```jsx
<section style={{
  backgroundImage: `url(${assetBase}backgrounds/background-landing-mint.png)`,
  backgroundSize: 'cover',
  backgroundPosition: 'center',
}}>
  {/* Konten hero */}
</section>
```

## Rekomendasi penempatan

- `hero-laboratory`: pengantar landing atau presentasi proyek.
- `hero-clinical-team`: bagian kolaborasi atau peran pengguna.
- `background-login-glass`: panel visual login; gunakan crop yang mempertahankan bagian kaca di bawah.
- `background-dashboard-light` / `background-dashboard-dark`: latar di belakang kartu dengan warna tema yang sesuai.
- `workflow-*`: panduan proses atau onboarding staf.
- `role-*`: kartu penjelasan hak akses setiap peran.
- `empty-*`: pesan daftar kosong; teks penjelasan dan tombol aksi tetap ditulis sebagai HTML.

Ilustrasi layar, sel, dan lintasan adalah visual konseptual. Gunakan keluaran analisis asli aplikasi untuk menampilkan hasil pemeriksaan.

## Katalog dan prompt

- [manifest.json](manifest.json): ID, judul, deskripsi, kategori, path relatif, dimensi aktual, format, alpha, sumber, dan ukuran file.
- [manifest.js](manifest.js): data yang sama untuk galeri lokal tanpa `fetch`.
- [prompts.json](prompts.json): prompt lengkap setiap PNG serta opsi transparansi yang dikirim ke image_gen.
- [icons.json](icons.json): metadata sumber ikon SVG.

Setelah menambah atau memperbarui aset beserta metadata sumbernya, bangun ulang katalog dari folder `frontend`:

```sh
node scripts/build-asset-catalog.mjs
```

Skrip memeriksa file, signature PNG, dimensi, kanal alpha yang diminta, serta ID dan path duplikat. Skrip tidak menghasilkan atau mengubah gambar.

## Validasi paket

- Seluruh 48 aset termuat di galeri tanpa gambar rusak atau error JavaScript.
- Filter background menampilkan 5 aset; pencarian dan reset filter berfungsi.
- Tata letak diperiksa di browser pada lebar desktop 1440 px dan mobile 390 px, tanpa overflow horizontal.
- Seluruh 17 PNG transparan telah diperiksa kanal alpha-nya.
- `npm run build` berhasil dan menyertakan seluruh aset serta galeri di hasil build.
