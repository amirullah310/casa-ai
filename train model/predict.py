"""Prediksi dengan detektor CASA.
Mendukung inferensi pada gambar, folder, video, dan webcam.
Menghasilkan kotak deteksi, skor keyakinan, dan FPS.
"""

import argparse
from pathlib import Path
from ultralytics import YOLO

MODEL_DIR = Path(__file__).resolve().parent

def run_inference(model_path: str, source: str, conf_thres: float = 0.25):
    """Jalankan inferensi detektor pada sumber yang ditentukan.

    Args:
        model_path (str): Path bobot detektor hasil training (misalnya best.pt).
        source (str): Path gambar, video, folder, atau '0' untuk webcam.
        conf_thres (float): Ambang keyakinan deteksi.
    """
    print(f"Loading model from {model_path}...")
    try:
        model = YOLO(model_path)
    except Exception as e:
        print(f"Error loading model: {e}")
        return
        
    print(f"Running inference on {source}...")
    
    # Jalankan prediksi
    results = model.predict(
        source=source,
        conf=conf_thres,
        save=True,          # Simpan gambar/video beranotasi
        save_txt=True,      # Simpan hasil deteksi ke berkas txt
        save_conf=True,     # Sertakan skor keyakinan di berkas txt
        project=str(MODEL_DIR.parent / "runs" / "detect"),
        name='exp',
        exist_ok=False      # Nama folder otomatis diberi nomor jika sudah ada
    )
    
    print(f"Inference complete. Results saved to {model.predictor.save_dir}")
    
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CASA detector inference")
    parser.add_argument("--model", type=str, default=str(MODEL_DIR / "runs/train_sperma_undersampled_cepat2/weights/best.pt"), help="Path to model weights")
    parser.add_argument("--source", type=str, required=True, help="Path to image, video, or folder. Use '0' for webcam.")
    parser.add_argument("--conf", type=float, default=0.25, help="Confidence threshold")
    
    args = parser.parse_args()
    
    run_inference(args.model, args.source, args.conf)
