"""Mesin pelacakan CASA-AI.
Memakai ByteTrack untuk melacak sperma yang dideteksi model (YOLO/RT-DETR).
Menghasilkan ID unik, kotak, skor keyakinan, dan lintasan setiap sperma.
"""

import cv2
import numpy as np
from pathlib import Path
from collections import defaultdict, deque
from ultralytics import RTDETR, YOLO
from utils.detection import sperm_class_ids
from utils.annotations import frame_annotations, attach_tracks

class SpermTracker:
    """Pelacak sperma: deteksi per frame + ByteTrack, lalu simpan lintasan per ID."""
    def __init__(self, model_path: str, conf_thres: float = 0.25):
        """Siapkan tracker dengan model hasil training.
        Mendukung model YOLO maupun RT-DETR.

        model_path : lokasi bobot model (best.pt), dipilih backend di main.py: trained_model_path()
        conf_thres : ambang keyakinan deteksi (0-1). Nilai 0.25 di sini hanya cadangan;
                     nilai sebenarnya dikirim dari kolom "Confidence Threshold" di web
                     -> backend main.py (analyze_video) -> pipeline.py (run_pipeline) -> ke sini.
        """
        # Coba muat sebagai YOLO dulu jika nama berisi 'yolo'; jika gagal, coba keduanya
        model_type = None
        try:
            if 'yolo' in model_path.lower() or 'best.pt' in model_path.lower():
                self.model = YOLO(model_path)
                model_type = "YOLO"
            else:
                self.model = RTDETR(model_path)
                model_type = "RT-DETR"
        except Exception:
            # Cadangan
            try:
                self.model = RTDETR(model_path)
                model_type = "RT-DETR"
            except Exception:
                self.model = YOLO(model_path)
                model_type = "YOLO"

        print(f"✓ Loaded {model_type} model from {Path(model_path).name}")
        # Simpan ambang keyakinan agar bisa dipakai di process_video (model.track conf=...)
        self.conf_thres = conf_thres
        # Nomor kelas yang dianggap "sperma tunggal". Model punya 3 kelas
        # {0: sperm, 1: cluster, 2: debris}; hasilnya [0] (lihat utils/detection.py).
        self.sperm_class_ids = sperm_class_ids(self.model.names)

        # Simpan riwayat lintasan untuk setiap ID yang dilacak
        # Format: { track_id: [(center_x, center_y, frame_idx), ...] }
        # Contoh: {5: [(105.0, 205.0, 0), (108.0, 207.0, 1), ...]} -> bahan perhitungan di motion.py
        self.trajectories = defaultdict(list)
        # Antrean jumlah sperma per frame (dihitung SEBELUM ByteTrack menyaring);
        # dipakai pipeline.py untuk median jumlah sperma -> estimasi konsentrasi
        self._detection_counts = deque()
        # Antrean kotak deteksi per frame untuk editor koreksi analis
        self._detection_boxes = deque()
        self.frame_detections = []
        # Daftarkan sebelum model.track() memasang callback-nya, yang mengganti
        # kotak deteksi dengan hanya kotak yang mendapat ID pelacakan.
        self.model.add_callback("on_predict_postprocess_end", self._capture_detection_counts)

    def _capture_detection_counts(self, predictor):
        """Hitung deteksi sperma sebelum ByteTrack menyaring kotak yang tidak mendapat ID."""
        # Dipanggil otomatis oleh Ultralytics setiap kali YOLO selesai memproses satu frame
        for result in predictor.results:
            boxes = result.boxes
            # Hitung kotak yang kelasnya termasuk sperm_class_ids ([0]):
            # np.isin -> True/False per kotak, .sum() -> jumlah yang True
            count = 0 if boxes is None else int(np.isin(
                boxes.cls.cpu().numpy().astype(int), self.sperm_class_ids
            ).sum())
            self._detection_counts.append(count)
            self._detection_boxes.append([] if boxes is None else frame_annotations(
                boxes.xyxy.cpu().numpy(), boxes.cls.cpu().numpy(), boxes.conf.cpu().numpy(), self.sperm_class_ids
            ))
        
    def process_video(self, video_path: str):
        """Proses video dengan detektor + ByteTrack.
        Menghasilkan data pelacakan frame demi frame.
        """
        self.trajectories.clear()
        self._detection_counts.clear()
        self._detection_boxes.clear()
        # Baca jumlah total frame video, dipakai untuk progress bar di web
        cap = cv2.VideoCapture(video_path)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        cap.release()

        # Jalankan deteksi (YOLO) + pelacakan (ByteTrack) sekaligus untuk seluruh video.
        # Ultralytics mendukung 'bytetrack.yaml' secara bawaan
        results = self.model.track(
            source=video_path,             # video yang diunggah analis
            tracker="bytetrack.yaml",      # metode pelacakan: ByteTrack (memberi ID tiap sperma)
            conf=self.conf_thres,          # ambang keyakinan, default 0.25: deteksi < 25% dibuang
            classes=self.sperm_class_ids,  # hanya kelas sperm ([0]); cluster & debris tidak dikeluarkan
            stream=True # Pakai generator agar hemat memori untuk video panjang (hasil dikirim per frame)
        )
        
        frame_idx = 0
        # r = hasil SATU frame (karena stream=True, diambil bergantian frame demi frame)
        for r in results:
            frame_data = []

            # Jika ada deteksi dan sudah diberi ID oleh ByteTrack
            if r.boxes is not None and r.boxes.id is not None:
                boxes = r.boxes.xyxy.cpu().numpy()              # posisi kotak [x1, y1, x2, y2] (kiri, atas, kanan, bawah)
                confs = r.boxes.conf.cpu().numpy()              # keyakinan tiap kotak (0-1)
                track_ids = r.boxes.id.cpu().numpy().astype(int)  # ID sperma dari ByteTrack

                for box, conf, track_id in zip(boxes, confs, track_ids):
                    x1, y1, x2, y2 = box
                    # Posisi sperma = titik tengah kotak.
                    # Contoh: kotak (100,200)-(110,210) -> titik tengah (105, 205)
                    center_x = (x1 + x2) / 2.0
                    center_y = (y1 + y2) / 2.0

                    # Perbarui riwayat lintasan: tambahkan posisi ini ke lintasan milik ID tersebut
                    self.trajectories[track_id].append((center_x, center_y, frame_idx))
                    
                    frame_data.append({
                        "id": int(track_id),
                        "box": [float(x1), float(y1), float(x2), float(y2)],
                        "confidence": float(conf),
                        "center": (float(center_x), float(center_y))
                    })
            
            if not self._detection_counts:
                raise RuntimeError("Hitungan deteksi sebelum tracking tidak tersedia.")
            # Gabungkan kotak deteksi frame ini dengan ID dari ByteTrack (untuk editor koreksi)
            self.frame_detections = attach_tracks(self._detection_boxes.popleft(), frame_data)
            # Kirim hasil frame ini ke pipeline.py:
            # nomor frame, total frame, gambar beranotasi (r.plot), data kotak+ID, jumlah sperma di frame ini
            yield frame_idx, total_frames, r.plot(), frame_data, self._detection_counts.popleft()
            frame_idx += 1
            
    def get_trajectory(self, track_id: int) -> list:
        """Ambil seluruh lintasan koordinat untuk satu ID sperma."""
        return self.trajectories.get(track_id, [])

    def get_all_trajectories(self) -> dict:
        """Ambil semua lintasan yang tercatat."""
        return dict(self.trajectories)
