// Aturan konfirmasi analis untuk peringatan kesesuaian input (lihat backend /submit).
export const ACK_NOTE_MIN = 10;

// True jika analisis terakhir ditandai dan wajib dikonfirmasi sebelum dikirim ke dokter.
// Analisis lama tanpa input_checks tidak ditahan.
export function needsInputAck(data) {
  const status = data?.input_checks?.status;
  return status !== undefined && status !== 'ok';
}

// True jika peringatan cek input sudah dikonfirmasi dan catatannya cukup panjang.
export function inputAckReady(ack) {
  return Boolean(ack?.confirmed) && (ack?.note || '').trim().length >= ACK_NOTE_MIN;
}
