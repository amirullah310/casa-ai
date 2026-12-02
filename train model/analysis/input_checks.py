"""
Pemeriksaan kesesuaian input video terhadap data latih model.

Tujuan: menandai video yang kemungkinan bukan sampel semen yang sesuai (mis. bakteri,
debris, perbesaran berbeda) agar analis memeriksanya sebelum hasil dikirim ke dokter.

Pemeriksaan ini TIDAK menghapus deteksi dan TIDAK mengubah angka hasil. Ambangnya diambil
dari distribusi data latih VISEM-Tracking (reference_profile.json), bukan rentang biologis
yang tervalidasi klinis, dan belum diuji pada video negatif (bakteri, leukosit, dsb.).
"""

import hashlib
import json
from functools import lru_cache
from pathlib import Path
from typing import Iterable, Optional

import numpy as np

PROFILE_PATH = Path(__file__).resolve().parent / "reference_profile.json"
CHECKS_VERSION = 1

STATUS_OK = "ok"
STATUS_NEEDS_REVIEW = "needs_review"


def box_size(box, frame_width: float, frame_height: float) -> float:
    """Ukuran kotak relatif frame; metrik sama dengan build_reference_profile.py."""
    left, top, right, bottom = box
    return float(np.sqrt(((right - left) / frame_width) * ((bottom - top) / frame_height)))


def summarize_detections(frames: Iterable[list], frame_width: float, frame_height: float) -> dict:
    """Ringkasan deteksi sperma seluruh frame. `frames` berisi daftar kotak per frame
    ({"box": [x1, y1, x2, y2], "label": "sperm", "confidence": float | None})."""
    if not frame_width or not frame_height:
        raise ValueError("Ukuran frame tidak tersedia untuk pemeriksaan input.")
    sizes, confidences, frames_total, frames_with = [], [], 0, 0
    for boxes in frames:
        frames_total += 1
        sperm = [box for box in boxes if box.get("label", "sperm") == "sperm"]
        if sperm:
            frames_with += 1
        for detection in sperm:
            sizes.append(box_size(detection["box"], frame_width, frame_height))
            # Kotak yang ditambahkan analis tidak memiliki nilai keyakinan model
            if isinstance(detection.get("confidence"), (int, float)):
                confidences.append(float(detection["confidence"]))
    return {
        "frames": frames_total,
        "frames_with_detections": frames_with,
        "detections": len(sizes),
        "median_box_size": float(np.median(sizes)) if sizes else None,
        "median_confidence": float(np.median(confidences)) if confidences else None,
        "model_confidences": len(confidences),
    }


@lru_cache(maxsize=4)
def _load_profile_cached(path: str, mtime: float) -> dict:
    """Baca profil referensi dari disk; di-cache per waktu modifikasi berkas."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_profile(path: Path = PROFILE_PATH) -> Optional[dict]:
    """Muat profil referensi data latih, atau None jika berkas tidak ada/rusak."""
    try:
        return _load_profile_cached(str(path), path.stat().st_mtime)
    except (OSError, ValueError):
        return None


@lru_cache(maxsize=8)
def _model_sha256_cached(path: str, mtime: float, size: int) -> str:
    """Hitung SHA-256 berkas model; di-cache per waktu modifikasi dan ukuran."""
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def model_sha256(model_path) -> Optional[str]:
    """Kembalikan sidik jari SHA-256 bobot model, atau None jika berkas tidak terbaca."""
    try:
        stat = Path(model_path).stat()
        return _model_sha256_cached(str(model_path), stat.st_mtime, stat.st_size)
    except OSError:
        return None


def _warning(code: str, message: str, measured=None, reference=None) -> dict:
    """Bentuk satu entri peringatan cek input (kode, pesan, nilai terukur, nilai acuan)."""
    return {"code": code, "message": message, "measured": measured, "reference": reference}


def _pct(value: float) -> str:
    """Format pecahan 0-1 menjadi teks persen dengan satu desimal."""
    return f"{value * 100:.1f}%"


def assess_input(summary: dict, quality: dict, profile: Optional[dict], model_sha: Optional[str]) -> dict:
    """Mengembalikan {status, warnings, measured, reference}. Status `needs_review` berarti
    analis wajib memeriksa video beranotasi dan mengonfirmasi sebelum mengirim ke dokter."""
    warnings = []
    reference = None

    if profile is None:
        warnings.append(_warning(
            "PROFILE_UNAVAILABLE",
            "Profil referensi data latih tidak ditemukan, sehingga kesesuaian video tidak dapat diperiksa.",
        ))
    elif model_sha is None or profile.get("model", {}).get("sha256") != model_sha:
        warnings.append(_warning(
            "PROFILE_MODEL_MISMATCH",
            "Profil referensi dibuat untuk bobot model yang berbeda. Jalankan ulang "
            "utils/build_reference_profile.py setelah model dilatih ulang.",
        ))
    else:
        size_ref = profile["box_size"]["per_image_median"]
        conf_ref = profile["confidence"]["per_image_median"]
        reference = {
            "box_size_range": [size_ref["p1"], size_ref["p99"]],
            "box_size_median": size_ref["p50"],
            "confidence_min": conf_ref["p1"],
            "confidence_median": conf_ref["p50"],
            "source": "persentil 1-99 data latih VISEM-Tracking",
        }

    if summary["detections"] == 0:
        warnings.append(_warning(
            "NO_SPERM_DETECTED",
            "Tidak ada sperma terdeteksi di seluruh frame. Periksa apakah video berisi sampel semen "
            "dengan fokus dan perbesaran yang sesuai.",
            measured={"detections": 0},
        ))
    elif reference is not None:
        low, high = reference["box_size_range"]
        size = summary["median_box_size"]
        if size is not None and not (low <= size <= high):
            direction = "lebih kecil" if size < low else "lebih besar"
            warnings.append(_warning(
                "OBJECT_SIZE_OUT_OF_RANGE",
                f"Ukuran objek yang terdeteksi (median {_pct(size)} dari frame) {direction} daripada rentang "
                f"data latih ({_pct(low)}-{_pct(high)}). Objek mungkin bukan sperma (mis. bakteri atau debris), "
                "atau perbesaran/resolusi kamera berbeda dari data latih.",
                measured={"median_box_size": size},
                reference={"range": [low, high]},
            ))
        confidence = summary["median_confidence"]
        if confidence is not None and confidence < reference["confidence_min"]:
            warnings.append(_warning(
                "LOW_DETECTION_CONFIDENCE",
                f"Median keyakinan deteksi ({confidence:.2f}) di bawah batas bawah data validasi "
                f"({reference['confidence_min']:.2f}). Model kurang yakin objek ini sperma.",
                measured={"median_confidence": confidence},
                reference={"minimum": reference["confidence_min"]},
            ))

    if summary["detections"] > 0 and quality is not None and quality.get("valid_track_ids") == 0:
        warnings.append(_warning(
            "NO_VALID_TRACKS",
            f"Tidak ada lintasan dengan minimal {quality.get('minimum_track_observations', 15)} pengamatan "
            "berurutan, sehingga motilitas tidak dapat dihitung.",
            measured={"valid_track_ids": 0, "total_track_ids": quality.get("total_track_ids")},
        ))

    return {
        "version": CHECKS_VERSION,
        "status": STATUS_NEEDS_REVIEW if warnings else STATUS_OK,
        "warnings": warnings,
        "measured": summary,
        "reference": reference,
        "profile_created_at": profile.get("created_at") if profile else None,
        "note": "Pemeriksaan membandingkan video dengan data latih; tidak menghapus deteksi dan "
                "belum diuji pada video negatif seperti bakteri.",
    }


def check_frames(frames: Iterable[list], frame_width, frame_height, quality, model_path) -> dict:
    """Satu langkah: ringkas deteksi lalu nilai terhadap profil untuk model yang dipakai."""
    summary = summarize_detections(frames, frame_width, frame_height)
    return assess_input(summary, quality, load_profile(), model_sha256(model_path))
