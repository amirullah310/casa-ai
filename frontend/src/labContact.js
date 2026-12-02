// Kontak laboratorium untuk landing page, diisi dari variabel VITE_LAB_* (lihat .env.example).
// Tidak ada nilai bawaan: kontak yang belum diatur tidak ditampilkan, bukan diisi contoh.

// Rapikan nilai teks; selain string dianggap kosong.
const clean = (value) => (typeof value === 'string' ? value.trim() : '');

// Nomor Indonesia ke format wa.me: 0812..., +62 812..., 62812... -> 62812...
export function whatsappNumber(raw) {
  const digits = clean(raw).replace(/\D/g, '');
  if (!digits) return '';
  if (digits.startsWith('62')) return digits;
  if (digits.startsWith('0')) return `62${digits.slice(1)}`;
  if (digits.startsWith('8')) return `62${digits}`;
  return digits;
}

// Buat tautan tel: dari nomor telepon.
export function telHref(raw) {
  const value = clean(raw);
  if (!value) return '';
  const plus = value.startsWith('+') ? '+' : '';
  return `tel:${plus}${value.replace(/\D/g, '')}`;
}

const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

// Susun data kontak lab dari variabel lingkungan VITE_LAB_*.
export function labContact(env = {}) {
  const name = clean(env.VITE_LAB_NAME);
  const address = clean(env.VITE_LAB_ADDRESS);
  const hours = clean(env.VITE_LAB_HOURS);
  const phone = clean(env.VITE_LAB_PHONE);
  const whatsapp = whatsappNumber(env.VITE_LAB_WHATSAPP);
  const email = clean(env.VITE_LAB_EMAIL);

  const channels = [];
  if (whatsapp) channels.push({ kind: 'whatsapp', label: 'WhatsApp', value: clean(env.VITE_LAB_WHATSAPP), href: `https://wa.me/${whatsapp}` });
  if (phone) channels.push({ kind: 'phone', label: 'Telepon', value: phone, href: telHref(phone) });
  if (email && EMAIL_PATTERN.test(email)) channels.push({ kind: 'email', label: 'Email', value: email, href: `mailto:${email}` });

  return { name, address, hours, channels, configured: Boolean(channels.length || address) };
}
