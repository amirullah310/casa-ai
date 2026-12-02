"""Asisten penggunaan aplikasi untuk staf (Claude API).

Asisten menjawab pertanyaan tentang cara memakai CASA-AI berdasarkan
assistant_knowledge.md. Asisten tidak membaca data pasien, tidak memberi
diagnosis, dan tidak mengubah data apa pun.
"""
import os
import re
import threading
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import List, Literal

import anthropic
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from auth_routes import require_roles
from database.db_connection import log_audit_event

router = APIRouter(prefix="/api/assistant", tags=["assistant"])

STAFF = Depends(require_roles("FRONT_OFFICE", "ANALYST", "PHYSICIAN", "SUPER_ADMIN"))

DEFAULT_MODEL = "claude-haiku-5-5"
MAX_OUTPUT_TOKENS = 1024
MAX_MESSAGES = 20
MAX_MESSAGE_CHARS = 2000

KNOWLEDGE_PATH = Path(__file__).with_name("assistant_knowledge.md")

ROLE_LABELS = {
    "FRONT_OFFICE": "Front Office",
    "ANALYST": "Analis (ATLM)",
    "PHYSICIAN": "Dokter",
    "SUPER_ADMIN": "Super Admin",
}

SYSTEM_RULES = """Anda adalah asisten penggunaan aplikasi CASA-AI untuk staf laboratorium. Jawab dalam bahasa Indonesia yang singkat, jelas, dan praktis.

Aturan:
- Gunakan hanya fakta dari dokumen pengetahuan di bawah. Jika jawabannya tidak ada di dokumen, katakan Anda tidak tahu dan sarankan bertanya ke Super Admin atau Kepala Laboratorium. Jangan mengarang nama menu, tombol, atau angka.
- Anda tidak memberi diagnosis, prognosis, saran terapi, atau penilaian kesuburan pasien, dan tidak menafsirkan hasil pasien tertentu. Untuk pertanyaan seperti itu, jelaskan bahwa interpretasi klinis adalah wewenang dokter penanggung jawab.
- Ambang klasifikasi dan rumus konsentrasi di aplikasi adalah prototipe yang belum divalidasi klinis. Jangan menyebutnya standar WHO.
- Anda tidak dapat membuka, mengubah, atau menghapus data di aplikasi. Jelaskan langkah yang harus dilakukan pengguna sendiri.
- Jangan meminta nama, nomor rekam medis, NIK, atau identitas pasien lain. Jika pengguna menuliskannya, jangan ulangi dan ingatkan agar tidak menulis identitas pasien di chat.
- Sesuaikan jawaban dengan peran pengguna. Jika tindakan yang ditanyakan bukan wewenang perannya, sebutkan peran yang berwenang.
- Tulis dalam teks biasa tanpa format Markdown (tanpa **, #, atau tabel). Gunakan "1." untuk langkah dan "-" untuk daftar. Hindari jawaban panjang yang tidak diminta.

<dokumen_pengetahuan>
{knowledge}
</dokumen_pengetahuan>"""

# Penyaring identitas sederhana: NIK (16 digit) dan nomor telepon Indonesia.
# Ini lapisan pengaman tambahan, bukan jaminan; pengguna tetap diingatkan di tampilan.
PII_PATTERNS = [
    re.compile(r"(?<!\d)\d{16}(?!\d)"),
    re.compile(r"(?<![\d+])(?:\+62|62|0)8\d{7,11}(?!\d)"),
]

PII_MESSAGE = "Pesan tampaknya memuat NIK atau nomor telepon. Hapus identitas pasien sebelum mengirim."


class ChatMessage(BaseModel):
    """Satu pesan dalam percakapan asisten (peran pengirim dan isinya)."""
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)


class ChatRequest(BaseModel):
    """Isi permintaan chat: riwayat percakapan yang dikirim ke asisten."""
    messages: List[ChatMessage] = Field(min_length=1, max_length=MAX_MESSAGES)


def assistant_model() -> str:
    """Nama model asisten dari env ASSISTANT_MODEL, atau model bawaan."""
    return os.environ.get("ASSISTANT_MODEL", "").strip() or DEFAULT_MODEL


def assistant_enabled() -> bool:
    """True jika ANTHROPIC_API_KEY sudah diatur sehingga asisten bisa dipakai."""
    return bool(os.environ.get("ANTHROPIC_API_KEY", "").strip())


def _rate_limit() -> tuple[int, int]:
    """(jumlah pesan, jendela detik) per pengguna dari env ASSISTANT_RATE_LIMIT, misalnya '30/3600'."""
    raw = os.environ.get("ASSISTANT_RATE_LIMIT", "30/3600")
    try:
        count, window = (int(part) for part in raw.split("/", 1))
        if count > 0 and window > 0:
            return count, window
    except ValueError:
        pass
    return 30, 3600


class RateLimiter:
    """Batas pemakaian per pengguna di memori proses. Direset bila server dimulai ulang."""

    def __init__(self):
        """Siapkan penyimpanan waktu pemakaian per pengguna dan kunci thread."""
        self._hits = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, user_id: int, now: float | None = None) -> bool:
        """Catat satu pemakaian dan kembalikan False jika pengguna melewati batas jendela waktu."""
        limit, window = _rate_limit()
        now = time.monotonic() if now is None else now
        with self._lock:
            hits = self._hits[user_id]
            while hits and now - hits[0] >= window:
                hits.popleft()
            if len(hits) >= limit:
                return False
            hits.append(now)
            return True

    def reset(self):
        """Kosongkan seluruh catatan pemakaian (dipakai oleh tes)."""
        with self._lock:
            self._hits.clear()


rate_limiter = RateLimiter()

_client = None
_client_lock = threading.Lock()


def get_client() -> anthropic.Anthropic:
    """Buat (sekali saja) dan kembalikan klien Anthropic bersama."""
    global _client
    with _client_lock:
        if _client is None:
            _client = anthropic.Anthropic(timeout=60.0, max_retries=2)
        return _client


def _knowledge() -> str:
    """Baca berkas pengetahuan asisten (assistant_knowledge.md)."""
    return KNOWLEDGE_PATH.read_text(encoding="utf-8")


def build_system(role: str) -> list:
    # Blok pertama identik untuk semua pengguna sehingga dapat di-cache;
    # peran pengguna diletakkan di blok terpisah setelah titik cache.
    """Susun prompt sistem: blok aturan + pengetahuan yang di-cache, lalu blok peran pengguna."""
    return [
        {
            "type": "text",
            "text": SYSTEM_RULES.format(knowledge=_knowledge()),
            "cache_control": {"type": "ephemeral"},
        },
        {"type": "text", "text": f"Peran pengguna saat ini: {ROLE_LABELS.get(role, role)}."},
    ]


def validate_conversation(messages: List[ChatMessage]) -> None:
    """Validasi urutan percakapan (bergantian, diawali dan diakhiri pengguna) dan tolak data identitas pasien."""
    if messages[0].role != "user" or messages[-1].role != "user":
        raise HTTPException(status_code=422, detail="Percakapan harus diawali dan diakhiri pesan pengguna.")
    for previous, current in zip(messages, messages[1:]):
        if previous.role == current.role:
            raise HTTPException(status_code=422, detail="Urutan pesan harus bergantian antara pengguna dan asisten.")
    for message in messages:
        if message.role == "user" and any(p.search(message.content) for p in PII_PATTERNS):
            raise HTTPException(status_code=422, detail=PII_MESSAGE)


def _audit(user: dict, result: str, after_state: dict | None = None, error: str | None = None) -> None:
    # Isi pesan tidak dicatat agar log audit tidak menyimpan teks bebas yang mungkin sensitif.
    """Catat pemakaian asisten ke log audit (hanya metadata, tanpa isi pesan)."""
    log_audit_event(
        actor_id=user["id"],
        actor_email=user["email"],
        actor_role=user["role"],
        action_type="ASSISTANT_CHAT",
        description="Menggunakan asisten aplikasi",
        after_state=after_state,
        result=result,
        error_message=error,
    )


@router.get("/status")
def assistant_status(user: dict = STAFF):
    """Endpoint status: apakah asisten aktif dan model apa yang dipakai."""
    return {"enabled": assistant_enabled(), "model": assistant_model() if assistant_enabled() else None}


@router.post("/chat")
def assistant_chat(payload: ChatRequest, user: dict = STAFF):
    """Endpoint chat: validasi, batasi laju, kirim ke Claude, lalu kembalikan jawaban teks."""
    if not assistant_enabled():
        raise HTTPException(status_code=503, detail="Asisten belum dikonfigurasi di server.")
    validate_conversation(payload.messages)
    if not rate_limiter.allow(user["id"]):
        raise HTTPException(status_code=429, detail="Batas pemakaian asisten tercapai. Coba lagi nanti.")

    model = assistant_model()
    try:
        response = get_client().messages.create(
            model=model,
            max_tokens=MAX_OUTPUT_TOKENS,
            thinking={"type": "disabled"},
            system=build_system(user["role"]),
            messages=[m.model_dump() for m in payload.messages],
        )
    except anthropic.RateLimitError:
        _audit(user, "FAILURE", error="rate_limited")
        raise HTTPException(status_code=503, detail="Layanan asisten sedang sibuk. Coba lagi sebentar lagi.")
    except anthropic.AuthenticationError:
        _audit(user, "FAILURE", error="authentication")
        raise HTTPException(status_code=503, detail="Kunci API asisten tidak valid. Hubungi Super Admin.")
    except anthropic.APIError as exc:
        _audit(user, "FAILURE", error=type(exc).__name__)
        raise HTTPException(status_code=502, detail="Asisten tidak dapat dihubungi. Coba lagi nanti.")

    text = "".join(block.text for block in response.content if block.type == "text").strip()
    if response.stop_reason == "refusal" or not text:
        text = "Maaf, saya tidak dapat menjawab pertanyaan itu. Untuk hal klinis, silakan konsultasikan dengan dokter penanggung jawab."
    truncated = response.stop_reason == "max_tokens"

    usage = response.usage
    _audit(user, "SUCCESS", after_state={
        "model": model,
        "stop_reason": response.stop_reason,
        "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens,
        "cache_read_input_tokens": getattr(usage, "cache_read_input_tokens", 0) or 0,
    })
    return {"reply": text, "truncated": truncated, "model": model}
