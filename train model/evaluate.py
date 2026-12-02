"""Evaluasi detektor CASA.
Menghitung Precision, Recall, F1, mAP50, dan mAP50-95 pada data validasi.
"""

import argparse
from pathlib import Path
from ultralytics import YOLO

MODEL_DIR = Path(__file__).resolve().parent

def evaluate_model(model_path: str, data_yaml: str):
    """Evaluasi detektor hasil training pada dataset yang diberikan."""
    print(f"Loading model from {model_path}...")
    try:
        model = YOLO(model_path)
    except Exception as e:
        print(f"Error loading model: {e}")
        return
        
    print(f"Evaluating on dataset {data_yaml}...")
    project = MODEL_DIR.parent / "runs" / "detect"
    metrics = model.val(data=data_yaml, project=str(project))
    
    print("\n--- Evaluation Results ---")
    print(f"mAP50-95: {metrics.box.map:.4f}")
    print(f"mAP50:    {metrics.box.map50:.4f}")
    
    # Objek metrik Ultralytics berisi larik precision dan recall
    # Ambil nilai skalar (rata-rata) pada ambang keyakinan
    try:
        p = metrics.box.mp
        r = metrics.box.mr
        f1 = (2 * p * r) / (p + r) if (p + r) > 0 else 0
        print(f"Precision (mean): {p:.4f}")
        print(f"Recall (mean):    {r:.4f}")
        print(f"F1 Score:         {f1:.4f}")
    except Exception:
        print(f"Note: Detailed P/R metrics are saved in {metrics.save_dir}.")
        
    print(f"Evaluation complete. Detailed results saved in {metrics.save_dir}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CASA detector evaluation")
    parser.add_argument("--model", type=str, default=str(MODEL_DIR / "runs/train_sperma_undersampled_cepat2/weights/best.pt"), help="Path to model weights")
    parser.add_argument("--data", type=str, default=str(MODEL_DIR / "dataset/dataset.yaml"), help="Path to data.yaml")
    
    args = parser.parse_args()
    evaluate_model(args.model, args.data)
