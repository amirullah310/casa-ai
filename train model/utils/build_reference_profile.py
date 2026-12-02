"""
Membangun profil referensi untuk pemeriksaan kesesuaian input (analysis/input_checks.py).

Profil berisi distribusi dari data latih dan perilaku model pada data validasi:
  - ukuran kotak sperma (label VISEM split train), relatif terhadap ukuran frame;
  - median keyakinan deteksi sperma per gambar (prediksi model pada split valid).

Profil terikat ke checksum bobot model. Setelah model dilatih ulang, jalankan lagi:

    python utils/build_reference_profile.py --model runs/<run>/weights/best.pt

Profil ini menggambarkan data latih, bukan rentang biologis yang tervalidasi klinis.
"""

import argparse
import hashlib
import json
import random
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

MODEL_DIR = Path(__file__).resolve().parents[1]
DEFAULT_PROFILE = MODEL_DIR / "analysis" / "reference_profile.json"
PERCENTILES = (1, 5, 25, 50, 75, 95, 99)


def sha256_file(path: Path) -> str:
    """Hitung SHA-256 sebuah berkas secara bertahap (per 1 MB)."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def box_size(width_fraction: float, height_fraction: float) -> float:
    """Ukuran kotak = rata-rata geometris lebar dan tinggi relatif frame (tak bergantung resolusi)."""
    return float(np.sqrt(width_fraction * height_fraction))


def percentiles(values) -> dict:
    """Hitung persentil (sesuai PERCENTILES) dari kumpulan nilai."""
    array = np.asarray(values, dtype=float)
    return {f"p{p}": float(np.percentile(array, p)) for p in PERCENTILES}


def label_size_stats(labels_dir: Path, sperm_ids: set[int]) -> dict:
    """Statistik ukuran kotak sperma dari berkas label YOLO (per kotak dan per gambar)."""
    per_box, per_image = [], []
    for label_file in sorted(labels_dir.glob("*.txt")):
        sizes = []
        for line in label_file.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if len(parts) >= 5 and int(parts[0]) in sperm_ids:
                sizes.append(box_size(float(parts[3]), float(parts[4])))
        if sizes:
            per_box.extend(sizes)
            per_image.append(float(np.median(sizes)))
    if not per_image:
        raise ValueError(f"Tidak ada label sperma di {labels_dir}.")
    return {
        "images": len(per_image),
        "boxes": len(per_box),
        "per_box": percentiles(per_box),
        "per_image_median": percentiles(per_image),
    }


def confidence_stats(model_path: Path, images_dir: Path, sample: int, conf: float, seed: int) -> dict:
    """Jalankan model pada sampel gambar dan ringkas sebaran skor keyakinan deteksi sperma."""
    from ultralytics import YOLO

    import sys
    sys.path.insert(0, str(MODEL_DIR))
    from utils.detection import sperm_class_ids

    model = YOLO(str(model_path))
    sperm_ids = sperm_class_ids(model.names)
    images = sorted(images_dir.glob("*.jpg")) + sorted(images_dir.glob("*.png"))
    if not images:
        raise ValueError(f"Tidak ada gambar di {images_dir}.")
    random.Random(seed).shuffle(images)
    images = images[:sample]
    per_image, with_detections = [], 0
    for start in range(0, len(images), 32):
        for result in model.predict([str(p) for p in images[start:start + 32]], conf=conf, classes=sperm_ids, verbose=False):
            confidences = result.boxes.conf.cpu().numpy() if result.boxes is not None else []
            if len(confidences):
                with_detections += 1
                per_image.append(float(np.median(confidences)))
    if not per_image:
        raise ValueError("Model tidak menghasilkan deteksi sperma pada sampel validasi.")
    return {
        "images_sampled": len(images),
        "images_with_detections": with_detections,
        "confidence_threshold": conf,
        "per_image_median": percentiles(per_image),
    }


def main():
    """Titik masuk CLI: bangun profil referensi data latih dan simpan sebagai JSON."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", type=Path, default=MODEL_DIR / "runs" / "train_sperma_undersampled_cepat2" / "weights" / "best.pt")
    parser.add_argument("--dataset", type=Path, default=MODEL_DIR / "dataset")
    parser.add_argument("--output", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument("--sample", type=int, default=600, help="Jumlah gambar validasi untuk distribusi keyakinan.")
    parser.add_argument("--conf", type=float, default=0.25, help="Ambang keyakinan bawaan pipeline.")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    import yaml
    names = yaml.safe_load((args.dataset / "dataset.yaml").read_text(encoding="utf-8"))["names"]
    names = dict(enumerate(names)) if isinstance(names, list) else {int(k): v for k, v in names.items()}
    # Hanya kelas sperma individual; kelas 2 diberi nama "debris" (di VISEM: "small or pinhead")
    label_sperm_ids = {k for k, v in names.items() if str(v).strip().lower() == "sperm"}

    profile = {
        "version": 1,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "model": {"file": args.model.name, "sha256": sha256_file(args.model)},
        "dataset": {
            "source": json.loads((args.dataset / "source.json").read_text(encoding="utf-8")).get("source")
            if (args.dataset / "source.json").exists() else None,
            "sperm_label_class_ids": sorted(label_sperm_ids),
        },
        "size_metric": "sqrt(box_width/frame_width * box_height/frame_height)",
        "box_size": label_size_stats(args.dataset / "labels" / "train", label_sperm_ids),
        "confidence": confidence_stats(args.model, args.dataset / "images" / "valid", args.sample, args.conf, args.seed),
        "note": "Distribusi data latih VISEM-Tracking dan perilaku model pada data validasi. "
                "Bukan rentang biologis yang tervalidasi klinis.",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: profile[k] for k in ("model", "box_size", "confidence")}, indent=2))


if __name__ == "__main__":
    main()
