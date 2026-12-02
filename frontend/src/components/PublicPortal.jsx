import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { API_BASE_URL } from '../api.js';
import {
  ArrowDown,
  ArrowRight,
  Check,
  Clock,
  Mail,
  MapPin,
  MessageCircle,
  Phone,
  Plus
} from 'lucide-react';
import { getRoleMode } from '../auth';
import '../landing.css';
import BrandLogos from './BrandLogos';
import CasaModel3D from './CasaModel3D';
import FloatingNav, { LandingNavBar } from './FloatingNav';
import LandingIllustrations from './LandingIllustrations';
import { labContact } from '../labContact';

// Ikon dari paket aset public/assets/casa/icons (gaya datar, palet teal/lime/mint).
// Dekoratif karena selalu berdampingan dengan teks, jadi alt kosong.
const ICON_BASE = `${import.meta.env.BASE_URL}assets/casa/icons/`;

// Ikon CASA dari folder aset.
function CasaIcon({ name, size = 44, className = 'lc-icon' }) {
  return <img src={`${ICON_BASE}${name}.svg`} alt="" width={size} height={size} className={className} loading="lazy" decoding="async" />;
}

// Alur kerja sesuai status pemeriksaan di backend (REGISTERED -> ... -> RELEASED)
const WORKFLOW_STEPS = [
  {
    art: 'appointment',
    role: 'Front Office',
    title: 'Registrasi dan jadwal',
    desc: 'Data pasien dicatat dan nomor rekam medis dibuat otomatis. Jadwal dipilih per slot 15 menit (maksimal 4 pasien per slot). Jika masa pantang diisi, sistem memeriksa rentang 2 sampai 7 hari.'
  },
  {
    art: 'qr-label',
    role: 'Front Office',
    title: 'Label dan serah terima',
    desc: 'Setiap sampel mendapat kode unik yang dicetak sebagai barcode dan QR. Jadwal masih bisa diubah atau dibatalkan selama sampel belum diterima laboratorium.'
  },
  {
    art: 'specimen-cup',
    role: 'Analis',
    title: 'Penerimaan dan data makroskopis',
    desc: 'Analis menerima sampel, lalu mengisi volume, waktu likuefaksi, viskositas, pH, dan penampakan. Sampel terkunci pada analis yang menerimanya.'
  },
  {
    art: 'video-upload',
    role: 'Analis',
    title: 'Analisis video',
    desc: 'Video mikroskop diunggah dengan profil kalibrasi yang dipilih. Progres ditampilkan per frame. Hasilnya berupa video beranotasi, heatmap lintasan, dan ringkasan metrik.'
  },
  {
    art: 'detection-review',
    role: 'Analis',
    title: 'Koreksi deteksi',
    desc: 'Kotak deteksi bisa dihapus, ditambah, digeser, atau ditandai bukan sperma. Lintasan diteruskan ke frame berikutnya lalu metrik dihitung ulang. Setiap revisi disimpan.'
  },
  {
    art: 'report',
    role: 'Analis',
    title: 'Kirim ke dokter',
    desc: 'Pengiriman hanya bisa dilakukan jika data makroskopis lengkap dan sudah ada analisis yang selesai.'
  },
  {
    art: 'physician',
    role: 'Dokter',
    title: 'Tinjauan dan tanda tangan',
    desc: 'Dokter melihat video, heatmap, angka hasil, dan perbandingannya dengan batas acuan WHO. Hasil disetujui dengan tanda tangan dan nomor SIP, atau dikembalikan ke analis disertai alasan.'
  },
  {
    art: 'report-approved',
    role: 'Dokter dan pasien',
    title: 'Rilis laporan',
    desc: 'Setelah dirilis, laporan tidak bisa diubah. Pasien membuka laporannya sendiri di portal lalu mencetak atau menyimpannya sebagai PDF.'
  }
];

// Menu yang tersedia untuk tiap peran di dashboard
const ROLES = {
  frontOffice: {
    label: 'Front Office',
    art: 'reception',
    menus: 'Ringkasan, Registrasi Pasien, List Pasien, Pemeriksaan & Sampel, Scan QR',
    desc: 'Mendaftarkan pasien dan pemeriksaan, mengatur jadwal, dan menyerahkan sampel ke laboratorium. Front Office tidak bisa melihat atau mengubah hasil analisis.',
    points: [
      'Pasien baru otomatis mendapat akun portal dengan kata sandi sementara',
      'Peringatan jika pasien sudah dijadwalkan di hari yang sama; pemaksaan wajib disertai alasan',
      'Cetak label barcode dan QR, serta scan QR untuk membuka data sampel'
    ]
  },
  analyst: {
    label: 'Analis',
    art: 'analyst',
    menus: 'Ringkasan, Sampel Masuk, Analisis Sampel, Hasil Analisis, Standar WHO 6th',
    desc: 'Menerima sampel, mengisi data makroskopis, menjalankan analisis video, memperbaiki deteksi yang keliru, lalu mengirim hasilnya ke dokter. Analis tidak bisa menyetujui atau merilis laporan.',
    points: [
      'Parameter kalibrasi bisa diubah untuk satu analisis tanpa mengubah preset tersimpan',
      'Editor koreksi per frame dengan pratinjau sebelum disimpan',
      'Video yang ukuran objek atau keyakinan deteksinya di luar data latih ditandai dan wajib dikonfirmasi sebelum dikirim ke dokter'
    ]
  },
  physician: {
    label: 'Dokter',
    art: 'physician',
    menus: 'Ringkasan, Tinjau Hasil, Hasil Analisis, Laporan & Tanda Tangan, Riwayat Laporan',
    desc: 'Meninjau hasil yang dikirim analis, menulis interpretasi klinis, menyetujui dengan tanda tangan, mengembalikan hasil untuk dikoreksi, dan merilis laporan.',
    points: [
      'Perbandingan hasil dengan batas bawah acuan WHO edisi 6 sebagai bahan pertimbangan',
      'Draf interpretasi dari AI bersifat opsional dan hanya aktif jika server dikonfigurasi',
      'Riwayat hanya berisi laporan yang ditandatangani dokter tersebut'
    ]
  },
  patient: {
    label: 'Pasien',
    art: 'patient',
    menus: 'Antrean Saya, Laporan Saya, Ubah Kata Sandi',
    desc: 'Melihat jadwal dan status pemeriksaan, serta membuka laporan miliknya yang sudah dirilis dokter.',
    points: [
      'Hanya laporan milik sendiri dengan status rilis yang bisa dibuka',
      'Video mentah dan data analisis internal tidak ditampilkan',
      'Laporan bisa dicetak atau disimpan sebagai PDF dari browser'
    ]
  },
  admin: {
    label: 'Super Admin',
    art: 'administrator',
    menus: 'Dashboard, Riwayat Laporan, Pengguna & Peran, Log Audit, Preset Kalibrasi, Standar WHO 6th',
    desc: 'Mengelola akun staf, preset kalibrasi, dan memantau operasional laboratorium. Super Admin tidak bisa menandatangani atau mengubah hasil klinis.',
    points: [
      'Dashboard volume, status, dan waktu proses per rentang tanggal, dengan ekspor PDF dan Excel',
      'Ekspor dashboard tidak memuat nama atau nomor rekam medis pasien',
      'Sistem menolak penonaktifan Super Admin aktif terakhir'
    ]
  }
};

// Ringkasan perhitungan di train model/analysis (motion, classifier, calibration)
const METRICS = [
  { name: 'VCL', how: 'Panjang lintasan dibagi durasi lintasan', unit: 'µm/s', note: 'Dipakai untuk klasifikasi' },
  { name: 'VSL', how: 'Jarak titik awal ke titik akhir dibagi durasi', unit: 'µm/s', note: '' },
  { name: 'LIN', how: 'VSL dibagi VCL', unit: '0 sampai 1', note: 'Dipakai untuk klasifikasi' },
  { name: 'VAP', how: 'Panjang lintasan setelah dua kali penghalusan posisi, dibagi durasi', unit: 'µm/s', note: 'Eksperimental' },
  { name: 'STR', how: 'VSL dibagi VAP', unit: '0 sampai 1', note: 'Eksperimental' },
  { name: 'WOB', how: 'VAP dibagi VCL', unit: '0 sampai 1', note: 'Eksperimental' },
  { name: 'ALH, BCF', how: 'Belum dihitung', unit: '-', note: 'Tidak tersedia' },
  { name: 'Jumlah sel', how: 'Median jumlah deteksi sperma per frame', unit: 'sel', note: 'Dipakai untuk konsentrasi' },
  { name: 'Konsentrasi', how: 'Jumlah sel × faktor pengenceran ÷ volume bidang pandang (lebar × tinggi piksel × skala² × kedalaman bilik)', unit: 'juta/mL', note: 'Estimasi' }
];

// Nilai di backend/clinical_interpretation.py (WHO_LOWER_LIMITS)
const WHO_REFERENCES = [
  { param: 'Volume', limit: '1,4 mL', source: 'Diisi analis' },
  { param: 'Konsentrasi', limit: '16 juta/mL', source: 'Estimasi dari video' },
  { param: 'Jumlah total', limit: '39 juta per ejakulat', source: 'Konsentrasi × volume' },
  { param: 'Motilitas total (PR + NP)', limit: '42%', source: 'Dari video' },
  { param: 'Motilitas progresif (PR)', limit: '30%', source: 'Dari video, memakai ambang aplikasi' },
  { param: 'pH', limit: '7,2', source: 'Diisi analis' }
];

const LAB_CONTACT = labContact(import.meta.env);

const CONTACT_ICONS = { whatsapp: MessageCircle, phone: Phone, email: Mail };

const FAQ_GROUPS = [
  { id: 'pasien', label: 'Untuk pasien' },
  { id: 'lab', label: 'Untuk laboratorium' },
];

const PATIENT_FAQS = [
  {
    q: 'Apa yang perlu disiapkan sebelum pemeriksaan?',
    a: 'Ikuti lama pantang (tidak ejakulasi) yang ditentukan laboratorium. Aplikasi menerima lama pantang 2 sampai 7 hari, dan pemeriksaan baru dijadwalkan setelah masa pantang selesai. Bawa kartu jadwal atau label QR yang diberikan petugas saat pendaftaran. Untuk persiapan lain, ikuti petunjuk petugas laboratorium.'
  },
  {
    q: 'Bagaimana cara melihat jadwal pemeriksaan saya?',
    a: 'Masuk ke portal dengan akun pasien, lalu buka menu Antrean Saya. Jadwal juga tercetak di kartu jadwal dari Front Office. Jika jadwal belum muncul, tanyakan kepada petugas Front Office.'
  },
  {
    q: 'Kapan hasil pemeriksaan bisa saya lihat?',
    a: 'Setelah video dianalisis, hasilnya diperiksa analis lalu ditinjau dokter penanggung jawab. Laporan baru muncul di menu Laporan Saya setelah dokter menyetujui dan merilisnya. Lama prosesnya bergantung pada jadwal laboratorium.'
  },
  {
    q: 'Bagaimana cara mengunduh laporan?',
    a: 'Buka menu Laporan Saya, pilih laporan, lalu tekan Cetak / Simpan PDF. Pilih "Simpan sebagai PDF" di jendela cetak untuk menyimpannya.'
  },
  {
    q: 'Saya lupa kata sandi. Apa yang harus dilakukan?',
    a: 'Portal belum menyediakan fitur atur ulang kata sandi sendiri. Hubungi laboratorium tempat Anda mendaftar. Setelah berhasil masuk, Anda dapat mengganti kata sandi di menu Ubah Kata Sandi.'
  },
  {
    q: 'Siapa saja yang bisa melihat data saya?',
    a: 'Pasien hanya bisa membuka laporannya sendiri yang sudah dirilis. Video mikroskop dan data analisis hanya dapat dibuka petugas laboratorium dan dokter sesuai perannya, dan setiap akses penting tercatat di log audit.'
  },
  {
    q: 'Bagaimana memahami angka di laporan saya?',
    a: 'Angka di laporan adalah hasil pengukuran yang sudah ditinjau dokter. Arti hasil bagi kondisi Anda dan langkah selanjutnya sebaiknya dibicarakan langsung dengan dokter penanggung jawab.'
  },
];

const LAB_FAQS = [
  {
    q: 'Apakah hasil CASA-AI merupakan diagnosis?',
    a: 'Bukan. Sistem menghasilkan estimasi dari video. Hasil diperiksa analis, lalu dokter menulis interpretasi dan memutuskan apakah laporan disetujui. Laporan tidak terbit tanpa persetujuan dokter.'
  },
  {
    q: 'Bagaimana sistem menentukan sperma progresif, non-progresif, dan imotil?',
    a: 'Setiap lintasan memakai satu segmen berurutan terpanjang dengan minimal 15 pengamatan. Lintasan masuk progresif (PR) jika VCL dan LIN keduanya mencapai ambang, imotil (IM) jika VCL di bawah ambang imotil, dan selain itu non-progresif (NP). Ambang bawaan adalah VCL 25 µm/s, LIN 0,8, dan imotil 5 µm/s. Ambang ini bisa diubah dan belum divalidasi secara klinis.'
  },
  {
    q: 'Mengapa kalibrasi harus diisi dengan benar?',
    a: 'Kecepatan dan konsentrasi bergantung pada skala piksel (µm/px), FPS, kedalaman bilik, dan faktor pengenceran. Skala piksel harus diukur dengan mikrometer pada mikroskop dan resolusi yang dipakai. Nilai bawaan hanya contoh. Pilihan bilik yang tersedia adalah Makler 10 µm, Leja 20 µm, Improved Neubauer 100 µm, atau kedalaman custom. Nilai yang dipakai disimpan bersama setiap hasil.'
  },
  {
    q: 'Video seperti apa yang bisa dianalisis?',
    a: 'File video dibaca dengan OpenCV dan sudah diuji dengan MP4 dan AVI. FPS diambil dari metadata video. Jika metadata tidak tersedia atau tidak sesuai, misalnya pada video slow motion, isi FPS secara manual. Foto tidak diterima karena motilitas memerlukan rekaman gerak.'
  },
  {
    q: 'Apa yang terjadi jika analisis gagal?',
    a: 'Analis melihat pesan kesalahan dan sistem tidak menyimpan angka pengganti. Sampel belum bisa dikirim ke dokter sampai ada analisis yang selesai. Jika bobot model tidak ditemukan atau file kalibrasi rusak, analisis langsung ditolak dengan pesan yang jelas.'
  },
  {
    q: 'Bagaimana pasien mendapatkan akun?',
    a: 'Akun pasien dibuat oleh Front Office saat pemeriksaan pertama didaftarkan. Kata sandi sementara hanya ditampilkan sekali dan bisa diganti pasien setelah masuk.'
  },
  {
    q: 'Apakah hasil bisa diubah setelah laporan dirilis?',
    a: 'Tidak. Sebelum laporan disetujui, dokter bisa mengembalikan hasil ke analis. Analisis ulang membuat hasil baru dan hasil lama tetap tersimpan. Setelah dirilis, laporan dan data pemeriksaannya terkunci.'
  }
];

// Empat tahap analisis di train model/pipeline.py
const PIPELINE_STEPS = [
  { title: 'Deteksi', desc: 'Setiap frame diproses model YOLO11n untuk menemukan posisi setiap sperma.' },
  { title: 'Pelacakan', desc: 'ByteTrack memberi ID yang sama untuk sel yang sama di frame berikutnya, sehingga terbentuk lintasan per sel.' },
  { title: 'Seleksi lintasan', desc: 'Untuk setiap ID diambil satu segmen berurutan terpanjang dengan minimal 15 pengamatan. Frame yang terputus tidak disambung.' },
  { title: 'Perhitungan dan klasifikasi', desc: 'Jarak piksel dikalikan skala µm/px dan waktu dihitung dari FPS. Lintasan lalu dikelompokkan menjadi PR, NP, atau IM berdasarkan ambang yang berlaku.' }
];

const CLASS_RULES = [
  { code: 'PR', name: 'Progresif', rule: 'VCL minimal 25 µm/s dan LIN minimal 0,8.' },
  { code: 'NP', name: 'Non-progresif', rule: 'Bergerak, tetapi tidak memenuhi syarat PR.' },
  { code: 'IM', name: 'Imotil', rule: 'VCL di bawah 5 µm/s.' }
];

const SECURITY_POINTS = [
  'Kata sandi disimpan sebagai hash PBKDF2-SHA256 dengan salt',
  'Sesi berlaku 8 jam. Token disimpan dalam bentuk hash, dan logout langsung mencabutnya',
  'Pesan login gagal sama untuk email yang salah dan kata sandi yang salah',
  'Video dan heatmap hasil hanya dibuka lewat tautan bertanda tangan yang berlaku 15 menit untuk analis atau dokter',
  'Nama berkas unggahan diganti ID acak, bukan nama asli dari pengguna',
  'Pasien hanya melihat laporan miliknya sendiri yang sudah dirilis'
];

// Judul bagian dengan eyebrow, judul, dan aksen.
function SectionHead({ id, eyebrow, title, accent, children }) {
  return (
    <div className="lc-section-head">
      <span className="lc-eyebrow">{eyebrow}</span>
      <h2 className="lc-h2" id={id}>
        {title} <em>{accent}</em>
      </h2>
      {children && <p className="lc-lead">{children}</p>}
    </div>
  );
}

// Landing page publik CASA-AI.
export default function PublicPortal({ onSwitchToDashboard }) {
  const navigate = useNavigate();
  const loggedIn = Boolean(getRoleMode());

  // Buka dashboard jika sudah login, jika belum ke halaman login.
  const handleGoToDashboard = () => {
    if (getRoleMode()) {
      if (onSwitchToDashboard) {
        onSwitchToDashboard();
      } else {
        navigate('/dashboard');
      }
    } else {
      navigate('/login');
    }
  };

  const [activeRole, setActiveRole] = useState('frontOffice');
  const [openFaq, setOpenFaq] = useState(0);
  const [faqGroup, setFaqGroup] = useState('pasien');
  const faqs = faqGroup === 'pasien' ? PATIENT_FAQS : LAB_FAQS;

  // Ganti kelompok FAQ (calon pasien atau laboratorium).
  const chooseFaqGroup = (id) => {
    setFaqGroup(id);
    setOpenFaq(0);
  };

  // Buka/tutup satu pertanyaan FAQ.
  const toggleFaq = (idx) => {
    setOpenFaq(openFaq === idx ? null : idx);
  };

  const role = ROLES[activeRole];
  const ctaLabel = loggedIn ? 'Buka dashboard' : 'Masuk ke dashboard';

  return (
    <div className="landing">
      <FloatingNav loggedIn={loggedIn} onLogin={handleGoToDashboard} />

      {/* ─── HERO: navbar, judul, dan ilustrasi muat dalam satu layar (100svh) ─── */}
      <div className="lc-first-screen">
      <header className="lc-top-nav">
        <LandingNavBar loggedIn={loggedIn} onLogin={handleGoToDashboard} />
      </header>

      <section className="lc-hero" id="hero">
        <h1 className="lc-hero-title">
          Gerak sperma terukur,
          <br />
          dokter <em>tetap memutuskan.</em>
        </h1>
        <p className="lc-hero-lead">
          CASA-AI mendeteksi dan melacak sperma pada video mikroskop, lalu menghitung kecepatan dan kelurusan geraknya. Analis memeriksa hasilnya, dan dokter menyetujuinya sebelum laporan sampai ke pasien.
        </p>
        <div className="lc-hero-actions">
          <button type="button" className="lc-btn lc-btn-dark" onClick={handleGoToDashboard}>
            {ctaLabel}
          </button>
          <a className="lc-btn-circle" href="#alur" aria-label="Lihat cara kerja">
            <ArrowDown size={18} />
          </a>
        </div>
      </section>

      <LandingIllustrations />
      </div>

      {/* ─── ALUR KERJA ─── */}
      <section className="lc-section" id="alur">
        <div className="lc-container">
          <SectionHead eyebrow="Cara kerja" title="Dari registrasi sampai" accent="laporan dirilis.">
            Setiap pemeriksaan melewati status Terdaftar, Diproses, Menunggu Tinjauan, Disetujui, dan Dirilis. Server menolak perpindahan status yang melompati urutan, dan setiap langkah dicatat dengan nama pelaku serta waktunya.
          </SectionHead>

          <ol className="lc-steps">
            {WORKFLOW_STEPS.map((step, idx) => {
              return (
                <li key={step.title} className="lc-step">
                  <div className="lc-step-top">
                    <span className="lc-step-num">{String(idx + 1).padStart(2, '0')}</span>
                    <CasaIcon name={step.art} />
                  </div>
                  <span className="lc-step-role">{step.role}</span>
                  <h3>{step.title}</h3>
                  <p>{step.desc}</p>
                </li>
              );
            })}
          </ol>
        </div>
      </section>

      {/* ─── MODEL 3D INTERAKTIF ─── */}
      <CasaModel3D />

      {/* ─── PERAN ─── */}
      <section className="lc-section lc-section-tint" id="peran">
        <div className="lc-container">
          <SectionHead eyebrow="Peran dan hak akses" title="Setiap akun hanya melihat" accent="bagian tugasnya.">
            Hak akses diperiksa di server untuk setiap permintaan, tidak hanya dengan menyembunyikan tombol di tampilan.
          </SectionHead>

          <div className="lc-tabs" role="tablist" aria-label="Pilih peran">
            {Object.entries(ROLES).map(([key, item]) => (
              <button
                key={key}
                type="button"
                role="tab"
                aria-selected={activeRole === key}
                className={`lc-tab${activeRole === key ? ' active' : ''}`}
                onClick={() => setActiveRole(key)}
              >
                {item.label}
              </button>
            ))}
          </div>

          <div className="lc-role-card" role="tabpanel">
            <div className="lc-role-main">
              <CasaIcon name={role.art} size={64} className="lc-icon lc-role-icon" />
              <h3>{role.label}</h3>
              <p>{role.desc}</p>
              <p className="lc-role-menus"><strong>Menu:</strong> {role.menus}</p>
            </div>
            <ul className="lc-checklist">
              {role.points.map((pt) => (
                <li key={pt}>
                  <span className="lc-check"><Check size={13} strokeWidth={3} aria-hidden="true" /></span>
                  <span>{pt}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      {/* ─── CARA KERJA ANALISIS ─── */}
      <section className="lc-section" id="analisis">
        <div className="lc-container">
          <SectionHead eyebrow="Cara kerja analisis" title="Dari frame video menjadi" accent="angka motilitas.">
            Model hanya bertugas mendeteksi dan melacak sel. Semua angka setelah itu dihitung dengan rumus tetap dari lintasan dan nilai kalibrasi, sehingga hasilnya dapat ditelusuri dan diulang.
          </SectionHead>

          <ol className="lc-pipeline">
            {PIPELINE_STEPS.map((step, idx) => (
              <li key={step.title}>
                <span className="lc-step-num">{String(idx + 1).padStart(2, '0')}</span>
                <h3>{step.title}</h3>
                <p>{step.desc}</p>
              </li>
            ))}
          </ol>

          <div className="lc-table-wrap">
            <table className="lc-table">
              <thead>
                <tr>
                  <th>Metrik</th>
                  <th>Cara dihitung</th>
                  <th>Satuan</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {METRICS.map((metric) => (
                  <tr key={metric.name}>
                    <td className="lc-td-strong">{metric.name}</td>
                    <td>{metric.how}</td>
                    <td className="lc-td-nowrap">{metric.unit}</td>
                    <td>{metric.note ? <span className="lc-tag">{metric.note}</span> : <span className="lc-muted">-</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <h3 className="lc-h3">Aturan klasifikasi bawaan <span className="lc-muted">(dapat diatur)</span></h3>
          <div className="lc-rules">
            {CLASS_RULES.map((item) => (
              <div key={item.code} className="lc-rule">
                <span className="lc-rule-code">{item.code}</span>
                <h4>{item.name}</h4>
                <p>{item.rule}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ─── ACUAN WHO ─── */}
      <section className="lc-section lc-section-tint" id="acuan">
        <div className="lc-container lc-container-narrow">
          <SectionHead eyebrow="Pembanding untuk dokter" title="Batas bawah acuan" accent="WHO edisi 6 (2021).">
            Saat meninjau hasil, dokter melihat perbandingan angka sampel dengan batas bawah acuan (persentil ke-5) di bawah ini. Nilai acuan ini belum diverifikasi oleh ahli laboratorium dan hanya menjadi pembanding, bukan kesimpulan.
          </SectionHead>

          <div className="lc-table-wrap">
            <table className="lc-table">
              <thead>
                <tr>
                  <th>Parameter</th>
                  <th>Batas bawah acuan</th>
                  <th>Sumber nilai di CASA-AI</th>
                </tr>
              </thead>
              <tbody>
                {WHO_REFERENCES.map((item) => (
                  <tr key={item.param}>
                    <td className="lc-td-strong">{item.param}</td>
                    <td className="lc-td-nowrap">{item.limit}</td>
                    <td>{item.source}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* ─── KEAMANAN ─── */}
      <section className="lc-section" id="keamanan">
        <div className="lc-container">
          <SectionHead eyebrow="Keamanan dan jejak audit" title="Data pasien dan rekaman" accent="dibatasi per peran." />

          <div className="lc-security">
            <div className="lc-panel">
              <CasaIcon name="shield-lock" className="lc-icon lc-panel-icon" />
              <h3>Akun, sesi, dan berkas</h3>
              <ul className="lc-checklist">
                {SECURITY_POINTS.map((item) => (
                  <li key={item}>
                    <span className="lc-check"><Check size={13} strokeWidth={3} aria-hidden="true" /></span>
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="lc-security-side">
              <div className="lc-panel">
                <CasaIcon name="audit-log" className="lc-icon lc-panel-icon" />
                <h3>Setiap tindakan penting tercatat</h3>
                <p>
                  Log audit mencatat login berhasil maupun gagal, registrasi, pemaksaan jadwal, penerimaan sampel, pengiriman ke dokter, persetujuan, pengembalian, rilis laporan, dan perubahan akun. Setiap catatan menyimpan pelaku, peran, waktu, dan target. Super Admin bisa menyaring log berdasarkan jenis tindakan.
                </p>
              </div>

              <div className="lc-panel lc-panel-note">
                <span className="lc-eyebrow">Batasan saat ini</span>
                <h3>Alat bantu laboratorium, bukan alat diagnosis</h3>
                <p>
                  Akurasi model belum divalidasi secara klinis pada data independen. ALH dan BCF belum dihitung. Satu ID lintasan belum tentu sama dengan satu sel, karena ID bisa berganti di tengah video. Konsentrasi masih berupa estimasi yang bergantung pada kalibrasi.
                </p>
                <div className="lc-tags">
                  <span className="lc-tag">Perlu tinjauan dokter</span>
                  <span className="lc-tag">Ambang dapat diatur</span>
                  <span className="lc-tag">Estimasi</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ─── FAQ ─── */}
      <section className="lc-section lc-section-tint" id="faq-section">
        <div className="lc-container lc-container-narrow">
          <SectionHead eyebrow="Tanya jawab" title="Pertanyaan yang" accent="sering diajukan." />

          <div className="lc-faq-tabs" role="tablist" aria-label="Kelompok pertanyaan">
            {FAQ_GROUPS.map((group) => (
              <button
                key={group.id}
                type="button"
                role="tab"
                id={`faq-tab-${group.id}`}
                aria-selected={faqGroup === group.id}
                aria-controls="faq-list"
                className={`lc-faq-tab${faqGroup === group.id ? ' active' : ''}`}
                onClick={() => chooseFaqGroup(group.id)}
              >
                {group.label}
              </button>
            ))}
          </div>

          <div className="lc-faq" id="faq-list" role="tabpanel" aria-labelledby={`faq-tab-${faqGroup}`}>
            {faqs.map((faq, idx) => {
              const isOpen = openFaq === idx;
              const panelId = `faq-panel-${faqGroup}-${idx}`;
              return (
                <div key={faq.q} className={`lc-faq-item${isOpen ? ' open' : ''}`}>
                  <button
                    type="button"
                    className="lc-faq-q"
                    onClick={() => toggleFaq(idx)}
                    aria-expanded={isOpen}
                    aria-controls={panelId}
                  >
                    <span>{faq.q}</span>
                    <Plus size={18} className="lc-faq-icon" aria-hidden="true" />
                  </button>
                  {isOpen && (
                    <div className="lc-faq-a" id={panelId}>
                      <p>{faq.a}</p>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* ─── KONTAK ─── */}
      <section className="lc-section" id="kontak">
        <div className="lc-container lc-container-narrow">
          <SectionHead eyebrow="Kontak" title="Masih ada" accent="pertanyaan?">
            Untuk jadwal, persiapan pemeriksaan, atau kendala akun, hubungi laboratorium tempat Anda mendaftar.
          </SectionHead>

          {LAB_CONTACT.configured ? (
            <div className="lc-contact">
              {LAB_CONTACT.name && <p className="lc-contact-name">{LAB_CONTACT.name}</p>}
              {LAB_CONTACT.channels.length > 0 && (
                <ul className="lc-contact-channels">
                  {LAB_CONTACT.channels.map((channel) => {
                    const Icon = CONTACT_ICONS[channel.kind];
                    const external = channel.kind === 'whatsapp';
                    return (
                      <li key={channel.kind}>
                        <a href={channel.href} className="lc-contact-link" {...(external ? { target: '_blank', rel: 'noreferrer' } : {})}>
                          <Icon size={20} aria-hidden="true" />
                          <span>
                            <span className="lc-contact-label">{channel.label}</span>
                            <span className="lc-contact-value">{channel.value}</span>
                          </span>
                        </a>
                      </li>
                    );
                  })}
                </ul>
              )}
              {(LAB_CONTACT.address || LAB_CONTACT.hours) && (
                <div className="lc-contact-meta">
                  {LAB_CONTACT.address && <p><MapPin size={16} aria-hidden="true" /> <span>{LAB_CONTACT.address}</span></p>}
                  {LAB_CONTACT.hours && <p><Clock size={16} aria-hidden="true" /> <span>{LAB_CONTACT.hours}</span></p>}
                </div>
              )}
            </div>
          ) : (
            <p className="lc-contact-empty">
              Hubungi petugas Front Office di laboratorium tempat Anda mendaftar.
            </p>
          )}

          <p className="lc-contact-note">
            Jangan mengirim hasil pemeriksaan atau data pribadi lewat pesan singkat. Pertanyaan tentang arti hasil sebaiknya dibicarakan langsung dengan dokter penanggung jawab.
          </p>
        </div>
      </section>

      {/* ─── AJAKAN ─── */}
      <section className="lc-cta">
        <h2 className="lc-h2">
          Siap mencoba <em>alur lengkapnya?</em>
        </h2>
        <p className="lc-lead">Masuk sebagai staf laboratorium atau pasien untuk membuka bagian yang sesuai dengan peran Anda.</p>
        <button type="button" className="lc-btn lc-btn-dark" onClick={handleGoToDashboard}>
          {ctaLabel}
          <ArrowRight size={16} aria-hidden="true" />
        </button>
      </section>

      {/* ─── FOOTER ─── */}
      <footer className="lc-footer">
        <div className="lc-container lc-footer-grid">
          <div className="lc-footer-brand">
            <div className="lc-footer-logo">
              <BrandLogos size={28} />
              <span className="lc-brand-name">CASA<span>·</span>AI</span>
            </div>
            <p>
              Aplikasi pendukung laboratorium untuk analisis motilitas sperma dari video mikroskop, dengan tinjauan analis dan persetujuan dokter sebelum laporan dirilis.
            </p>
          </div>

          <div className="lc-footer-col">
            <h4>Navigasi</h4>
            <ul>
              <li><a href="#alur">Alur kerja</a></li>
              <li><a href="#peran">Peran dan hak akses</a></li>
              <li><a href="#analisis">Cara kerja analisis</a></li>
              <li><a href="#acuan">Acuan WHO</a></li>
              <li><a href="#faq-section">Tanya jawab</a></li>
              <li><a href="#kontak">Kontak</a></li>
            </ul>
          </div>

          <div className="lc-footer-col">
            <h4>Akses</h4>
            <ul>
              <li><a href="/login" onClick={(e) => { e.preventDefault(); handleGoToDashboard(); }}>Masuk staf dan pasien</a></li>
              <li><a href={`${API_BASE_URL}/docs`} target="_blank" rel="noreferrer">Dokumentasi API</a></li>
            </ul>
          </div>

          <div className="lc-footer-col">
            <h4>Pemberitahuan</h4>
            <p>
              Hasil CASA-AI adalah estimasi dan bukan diagnosis. Interpretasi klinis dan keputusan terapi ditetapkan oleh dokter penanggung jawab.
            </p>
          </div>
        </div>
        <div className="lc-container">
          <div className="lc-footer-bottom">© 2026 CASA-AI</div>
        </div>
      </footer>
    </div>
  );
}
