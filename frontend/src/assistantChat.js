// Logika asisten aplikasi staf, dipisah dari komponen agar dapat diuji.

export const ASSISTANT_ROLES = ['frontoffice', 'analis', 'dokter', 'superadmin'];
export const MAX_MESSAGE_CHARS = 2000;
export const MAX_HISTORY = 20;

export const PII_WARNING = 'Pesan tampaknya memuat NIK atau nomor telepon. Hapus identitas pasien sebelum mengirim.';

// Sama dengan penyaring di server (assistant_routes.PII_PATTERNS).
const PII_PATTERNS = [
  /(?<!\d)\d{16}(?!\d)/,
  /(?<![\d+])(?:\+62|62|0)8\d{7,11}(?!\d)/,
];

// True jika peran ini boleh memakai asisten staf.
export function canUseAssistant(roleId) {
  return ASSISTANT_ROLES.includes(roleId);
}

// Deteksi NIK atau nomor telepon di teks agar tidak terkirim ke asisten.
export function containsPatientIdentifier(text) {
  return PII_PATTERNS.some((pattern) => pattern.test(text));
}

// Pesan kesalahan untuk draf pertanyaan (kosong, terlalu panjang, atau berisi data pribadi); string kosong jika valid.
export function draftError(text) {
  const value = text.trim();
  if (!value) return 'Tulis pertanyaan terlebih dahulu.';
  if (value.length > MAX_MESSAGE_CHARS) return `Pertanyaan maksimal ${MAX_MESSAGE_CHARS} karakter.`;
  if (containsPatientIdentifier(value)) return PII_WARNING;
  return '';
}

// Riwayat yang dikirim ke server: hanya pesan percakapan, maksimal MAX_HISTORY,
// selalu diawali pesan pengguna dan berselang-seling.
export function requestMessages(history, question) {
  const turns = history
    .filter((m) => (m.role === 'user' || m.role === 'assistant') && !m.error)
    .map(({ role, content }) => ({ role, content }));
  const merged = [];
  for (const turn of [...turns, { role: 'user', content: question.trim() }]) {
    if (merged.length && merged[merged.length - 1].role === turn.role) merged[merged.length - 1] = turn;
    else merged.push(turn);
  }
  let trimmed = merged.slice(-MAX_HISTORY);
  while (trimmed.length && trimmed[0].role !== 'user') trimmed = trimmed.slice(1);
  return trimmed;
}

// Ubah error dari server menjadi pesan yang mudah dipahami pengguna.
export function assistantErrorMessage(error) {
  const status = error?.response?.status;
  const detail = error?.response?.data?.detail;
  if (typeof detail === 'string' && detail) return detail;
  if (status === 429) return 'Batas pemakaian asisten tercapai. Coba lagi nanti.';
  if (status === 401) return 'Sesi berakhir. Silakan masuk kembali.';
  if (!error?.response) return 'Server tidak dapat dihubungi. Periksa koneksi lalu coba lagi.';
  return 'Asisten tidak dapat menjawab saat ini. Coba lagi nanti.';
}

export const SUGGESTED_QUESTIONS = {
  frontoffice: ['Bagaimana cara mendaftarkan pemeriksaan baru?', 'Berapa lama pantang yang diterima?'],
  analis: ['Apa saja yang diisi di data makroskopis?', 'Apa arti peringatan OBJECT_SIZE_OUT_OF_RANGE?', 'Bagaimana cara mengukur skala µm/px?'],
  dokter: ['Bagaimana cara mengembalikan kasus ke analis?', 'Apa beda VCL, VSL, dan LIN?'],
  superadmin: ['Kapan profil referensi model perlu dibuat ulang?', 'Bagaimana cara menyimpan preset kalibrasi?'],
};
