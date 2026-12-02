// Analisis hanya menerima video: motilitas memerlukan gerak antarframe.
// Daftar ekstensi sama dengan VIDEO_EXTENSIONS di backend/main.py; server tetap memeriksa ulang isi berkas.
export const VIDEO_EXTENSIONS = ['.mp4', '.m4v', '.mov', '.avi', '.mkv', '.webm'];
export const VIDEO_ACCEPT = ['video/*', ...VIDEO_EXTENSIONS].join(',');
export const VIDEO_ONLY_MESSAGE = 'Hanya file video yang dapat dianalisis (.mp4, .mov, .avi, .mkv, .webm). '
  + 'Foto tidak didukung karena motilitas memerlukan rekaman gerak.';

// True jika berkas tampak sebagai video (dari tipe MIME atau ekstensinya).
export function isVideoFile(file) {
  if (!file) return false;
  const type = (file.type || '').toLowerCase();
  if (type.startsWith('image/')) return false;
  const name = (file.name || '').toLowerCase();
  const dot = name.lastIndexOf('.');
  return dot >= 0 && VIDEO_EXTENSIONS.includes(name.slice(dot));
}
