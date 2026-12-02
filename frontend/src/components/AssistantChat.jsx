import { useEffect, useRef, useState } from 'react';
import axios from 'axios';
import { MessageCircleQuestion, X, Send, RotateCcw } from 'lucide-react';
import { API_BASE_URL } from '../api.js';
import { getAuthHeader } from '../auth';
import {
  MAX_MESSAGE_CHARS, SUGGESTED_QUESTIONS, assistantErrorMessage, draftError, requestMessages,
} from '../assistantChat';

// Widget chat asisten staf: tombol mengambang dan panel percakapan.
export default function AssistantChat({ roleId }) {
  const [open, setOpen] = useState(false);
  const [status, setStatus] = useState('unknown'); // unknown | loading | enabled | disabled | error (status asisten)
  const [messages, setMessages] = useState([]);
  const [draft, setDraft] = useState('');
  const [sending, setSending] = useState(false);
  const [inputError, setInputError] = useState('');
  const listRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    if (!open || status !== 'unknown') return;
    setStatus('loading');
    axios.get(`${API_BASE_URL}/api/assistant/status`, { headers: getAuthHeader() })
      .then(({ data }) => setStatus(data.enabled ? 'enabled' : 'disabled'))
      .catch(() => setStatus('error'));
  }, [open, status]);

  useEffect(() => {
    if (open) inputRef.current?.focus();
  }, [open, status]);

  useEffect(() => {
    const list = listRef.current;
    if (!list) return;
    // Jawaban baru: tampilkan dari awal jawaban, bukan dari akhirnya.
    const last = list.querySelector('.assistant-msg:last-of-type');
    if (!sending && last?.classList.contains('assistant')) {
      list.scrollTo({ top: Math.max(0, last.offsetTop - list.offsetTop - 12) });
    } else {
      list.scrollTo({ top: list.scrollHeight });
    }
  }, [messages, sending]);

  useEffect(() => {
    if (!open) return undefined;
    // Tutup panel saat tombol Escape ditekan.
    const onKey = (event) => { if (event.key === 'Escape') setOpen(false); };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open]);

  // Kirim pertanyaan ke backend lalu tambahkan jawabannya ke percakapan.
  const send = async (text) => {
    const question = text.trim();
    const problem = draftError(question);
    if (problem) { setInputError(problem); return; }
    setInputError('');
    const payload = requestMessages(messages, question);
    setMessages((prev) => [...prev, { role: 'user', content: question }]);
    setDraft('');
    setSending(true);
    try {
      const { data } = await axios.post(`${API_BASE_URL}/api/assistant/chat`, { messages: payload }, { headers: getAuthHeader() });
      const content = data.truncated ? `${data.reply}\n\n(Jawaban terpotong. Ajukan pertanyaan yang lebih spesifik.)` : data.reply;
      setMessages((prev) => [...prev, { role: 'assistant', content }]);
    } catch (error) {
      setMessages((prev) => [...prev, { role: 'assistant', content: assistantErrorMessage(error), error: true }]);
    } finally {
      setSending(false);
    }
  };

  // Kirim draf saat form disubmit.
  const onSubmit = (event) => {
    event.preventDefault();
    if (!sending) send(draft);
  };

  // Enter mengirim pesan; Shift+Enter membuat baris baru.
  const onKeyDown = (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      if (!sending) send(draft);
    }
  };

  const suggestions = SUGGESTED_QUESTIONS[roleId] ?? [];

  return (
    <>
      {!open && (
        <button type="button" className="assistant-launcher" onClick={() => setOpen(true)} aria-label="Buka asisten aplikasi">
          <MessageCircleQuestion size={18} />
          <span>Tanya asisten</span>
        </button>
      )}

      {open && (
        <section className="assistant-panel" role="dialog" aria-label="Asisten aplikasi CASA-AI">
          <header className="assistant-head">
            <div>
              <p className="assistant-eyebrow">Bantuan penggunaan</p>
              <h2>Asisten CASA-AI</h2>
            </div>
            <div className="assistant-head-actions">
              {messages.length > 0 && (
                <button type="button" className="assistant-icon-btn" onClick={() => { setMessages([]); setInputError(''); }} title="Mulai percakapan baru" aria-label="Mulai percakapan baru">
                  <RotateCcw size={16} />
                </button>
              )}
              <button type="button" className="assistant-icon-btn" onClick={() => setOpen(false)} title="Tutup" aria-label="Tutup asisten">
                <X size={18} />
              </button>
            </div>
          </header>

          <p className="assistant-notice">
            Menjawab cara memakai aplikasi, bukan menilai hasil pasien. Jangan tulis nama, NIK, atau nomor telepon pasien.
          </p>

          <div className="assistant-body" ref={listRef} aria-live="polite">
            {status === 'loading' && <p className="assistant-state">Memeriksa layanan asisten…</p>}
            {status === 'disabled' && <p className="assistant-state">Asisten belum dikonfigurasi di server. Hubungi Super Admin.</p>}
            {status === 'error' && (
              <p className="assistant-state">
                Status asisten tidak dapat dimuat.{' '}
                <button type="button" className="assistant-link" onClick={() => setStatus('unknown')}>Coba lagi</button>
              </p>
            )}

            {status === 'enabled' && messages.length === 0 && (
              <div className="assistant-empty">
                <p>Tanyakan langkah kerja, arti parameter, atau peringatan di aplikasi.</p>
                <div className="assistant-suggestions">
                  {suggestions.map((q) => (
                    <button key={q} type="button" className="assistant-chip" onClick={() => send(q)} disabled={sending}>{q}</button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((m, i) => (
              <div key={i} className={`assistant-msg ${m.role}${m.error ? ' error' : ''}`}>{m.content}</div>
            ))}
            {sending && <div className="assistant-msg assistant typing">Menulis jawaban…</div>}
          </div>

          <form className="assistant-form" onSubmit={onSubmit}>
            {inputError && <p className="assistant-input-error" role="alert">{inputError}</p>}
            <div className="assistant-input-row">
              <textarea
                ref={inputRef}
                value={draft}
                onChange={(e) => { setDraft(e.target.value); if (inputError) setInputError(''); }}
                onKeyDown={onKeyDown}
                placeholder={status === 'enabled' ? 'Tulis pertanyaan…' : 'Asisten tidak tersedia'}
                rows={2}
                maxLength={MAX_MESSAGE_CHARS}
                disabled={status !== 'enabled'}
                aria-label="Pertanyaan untuk asisten"
              />
              <button type="submit" className="assistant-send" disabled={status !== 'enabled' || sending || !draft.trim()} aria-label="Kirim">
                <Send size={16} />
              </button>
            </div>
          </form>
        </section>
      )}
    </>
  );
}
