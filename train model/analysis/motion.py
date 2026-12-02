"""Mesin analisis gerak CASA-AI.
Menghitung besaran gerak sperma (jarak, kecepatan, linearitas, dan lainnya)
dari lintasan hasil pelacakan. Memakai OpenCV dan NumPy.
"""

import math
import numpy as np
from typing import List, Dict

class MotionAnalyzer:
    """Penganalisis gerak: mengubah lintasan piksel per frame menjadi metrik kinematika dalam µm dan detik."""
    SMOOTHING_PASSES = 2

    @classmethod
    def method_snapshot(cls):
        """Catat metode estimasi VAP eksperimental yang dipakai, agar setiap hasil dapat direproduksi."""
        return {
            "version": "trajectory-v2",
            "vap_method": "time_weighted_neighbor_average",
            "smoothing_passes": cls.SMOOTHING_PASSES,
            "smoothing_endpoints": "fixed",
            "ratio_aggregation": "mean_of_per_track_ratios",
            "zero_denominator_ratios": "null_excluded_from_mean",
        }

    @classmethod
    def smooth_path(cls, pts, frames):
        """Ratakan setiap titik dengan tetangganya (interpolasi menurut waktu) sebanyak dua kali.

        Titik awal dan akhir tidak diubah. Setiap langkah mengganti sebuah titik dengan
        titik tengah antara dirinya dan interpolasi linear tetangganya menurut waktu.
        Lintasan lurus berkecepatan konstan tetap terjaga, termasuk bila sampel tidak teratur.
        VAP adalah estimasi eksperimental, bukan metrik terkalibrasi vendor/WHO.
        """
        smoothed = pts.copy()
        weights = ((frames[1:-1] - frames[:-2]) / (frames[2:] - frames[:-2]))[:, None]
        for _ in range(cls.SMOOTHING_PASSES):
            neighbours = (1 - weights) * smoothed[:-2] + weights * smoothed[2:]
            smoothed[1:-1] = .5 * smoothed[1:-1] + .5 * neighbours
        return smoothed

    def __init__(self, fps: float = 30.0, um_per_pixel: float = 1.0):
        """Args:
            fps (float): Jumlah frame per detik video (untuk konversi waktu).
            um_per_pixel (float): Mikrometer yang diwakili oleh satu piksel.
        """
        if not math.isfinite(fps) or fps <= 0:
            raise ValueError("FPS harus positif dan terbatas.")
        if not math.isfinite(um_per_pixel) or um_per_pixel <= 0:
            raise ValueError("Skala piksel harus positif dan terbatas (um/px).")
        self.fps = fps
        self.um_per_pixel = um_per_pixel

    def analyze_trajectory(self, trajectory: List[tuple]) -> Dict[str, float]:
        """Analisis satu lintasan.
        Format lintasan: [(center_x, center_y, frame_idx), ...]

        Mengembalikan dictionary berisi parameter gerak hasil perhitungan.
        """
        if len(trajectory) < 2:
            return {
                "distance": 0.0,
                "speed": 0.0,
                "trajectory_length": 0.0,
                "movement_duration": 0.0,
                "linearity": 0.0,
                "average_speed": 0.0,
                "maximum_speed": 0.0,
                "straight_line_speed": 0.0,
                "average_path_speed": None,
                "straightness": None,
                "wobble": None,
                "observation_count": len(trajectory),
            }
            
        pts = np.array([[pt[0], pt[1]] for pt in trajectory], dtype=float)
        frames = np.array([pt[2] for pt in trajectory], dtype=float)
        if not np.all(np.isfinite(pts)) or not np.all(np.isfinite(frames)):
            raise ValueError("Koordinat dan indeks frame harus berupa angka terbatas.")
        
        # Jarak = jarak Euclidean antar titik tengah yang berurutan
        diffs = np.diff(pts, axis=0)
        distances = np.linalg.norm(diffs, axis=1) * self.um_per_pixel
        
        # Selisih frame (menangani frame yang terlewat saat pelacakan)
        frame_diffs = np.diff(frames)
        if np.any(frame_diffs <= 0):
            raise ValueError("Indeks frame lintasan harus meningkat.")
        time_diffs = frame_diffs / self.fps
        
        # Kecepatan = Jarak / Waktu
        speeds = distances / time_diffs
        
        # Panjang lintasan = total jarak yang ditempuh
        traj_length = float(np.sum(distances))
        
        # Durasi gerak = rentang frame terlacak / fps
        move_duration = (frames[-1] - frames[0]) / self.fps
        
        # Jarak lurus (titik awal ke titik akhir)
        straight_distance = np.linalg.norm(pts[-1] - pts[0]) * self.um_per_pixel
        
        # LIN (Linearity) = Jarak lurus / Panjang lintasan  (setara VSL / VCL)
        # Nilai 0-1: makin mendekati 1, gerak makin lurus.
        linearity = straight_distance / traj_length if traj_length > 0 else 0.0

        # Statistik gabungan
        # VCL (Curvilinear Velocity) = Panjang lintasan zig-zag sebenarnya / durasi
        avg_speed = traj_length / move_duration
        max_speed = float(np.max(speeds)) if len(speeds) > 0 else 0.0

        # Haluskan lintasan zig-zag menjadi "jalur rata-rata" (dipakai untuk VAP)
        smoothed = self.smooth_path(pts, frames)
        average_path_length = float(np.linalg.norm(np.diff(smoothed, axis=0), axis=1).sum() * self.um_per_pixel)
        # VAP (Average Path Velocity) = Panjang jalur yang sudah dihaluskan / durasi
        average_path_speed = average_path_length / move_duration
        # STR (Straightness) = Jarak lurus / Panjang jalur halus  (setara VSL / VAP)
        straightness = float(straight_distance / average_path_length) if average_path_length > 0 else None
        # WOB (Wobble) = Panjang jalur halus / Panjang lintasan  (setara VAP / VCL)
        wobble = average_path_length / traj_length if traj_length > 0 else None

        return {
            "distance": straight_distance, # Jarak bersih (lurus)
            "trajectory_length": traj_length, # Jarak kotor (sepanjang lintasan)
            "movement_duration": move_duration,
            "linearity": linearity, # LIN
            "average_speed": avg_speed, # VCL
            "maximum_speed": max_speed,
            # VSL (Straight-Line Velocity) = Jarak lurus awal-akhir / durasi
            "straight_line_speed": float(straight_distance / move_duration), # VSL
            "average_path_speed": average_path_speed, # VAP
            "average_path_length": average_path_length,
            "straightness": straightness, # STR
            "wobble": wobble, # WOB
            "observation_count": len(trajectory),
        }

    def analyze_all(self, trajectories: dict) -> dict:
        """Analisis semua lintasan.
        Mengembalikan { track_id: stats_dict }.

        Contoh:
            masuk : {5: [(105, 205, 0), (108, 207, 1), ...], 12: [...]}   (dari tracker.py)
            keluar: {5: {"average_speed": 40.2, "linearity": 0.91, ...}, 12: {...}}
        Hasilnya dipakai classifier.classify_all() dan get_aggregate_statistics().
        """
        results = {}                                    # wadah hasil, kunci = ID sperma
        for track_id, traj in trajectories.items():     # ulangi untuk setiap sperma
            # Hitung VCL, VSL, LIN, dst. untuk satu sperma, lalu simpan dengan ID-nya
            results[track_id] = self.analyze_trajectory(traj)
        return results

    def get_aggregate_statistics(self, all_stats: Dict[int, Dict[str, float]]) -> Dict[str, float]:
        """Hitung statistik gerak gabungan dari seluruh sperma yang terlacak.

        Masuk : hasil analyze_all() -> {ID: {kecepatan, linearitas, ...}} per sperma
        Keluar: SATU ringkasan untuk seluruh sampel (rata-rata semua sperma),
                yang tampil di laporan dan kartu hasil web (VCL, VSL, VAP, LIN, ...).
        """
        # Pengaman: jika tidak ada sperma yang valid, kembalikan 0/None
        # (mencegah error np.mean pada daftar kosong)
        if not all_stats:
            return {
                "average_speed": 0.0,
                "maximum_speed": 0.0,
                "average_distance": 0.0,
                "average_track_frames": 0.0,
                "average_straight_line_speed": 0.0,
                "average_linearity": 0.0,
                "average_path_speed": None,
                "average_straightness": None,
                "average_wobble": None,
                "straightness_track_count": 0,
                "wobble_track_count": 0,
            }
            
        # Kumpulkan satu jenis nilai dari SEMUA sperma ke dalam satu daftar.
        # Contoh: speeds = [40.2, 30.1, 2.0, ...]  (VCL tiap sperma)
        # .get(kunci, 0.0) -> ambil nilainya; jika kunci tidak ada, pakai 0.0
        speeds = [s.get("average_speed", 0.0) for s in all_stats.values()]          # VCL tiap sperma
        max_speeds = [s.get("maximum_speed", 0.0) for s in all_stats.values()]      # kecepatan tertinggi tiap sperma
        distances = [s.get("trajectory_length", 0.0) for s in all_stats.values()]   # panjang lintasan tiap sperma (µm)
        observations = [s["observation_count"] for s in all_stats.values()]          # jumlah frame terlacak tiap sperma
        # VAP, STR, WOB bisa bernilai None (tidak bisa dihitung) -> sperma tsb. dilewati, bukan dianggap 0
        path_speeds = [s["average_path_speed"] for s in all_stats.values() if s.get("average_path_speed") is not None]
        straightness = [s["straightness"] for s in all_stats.values() if s.get("straightness") is not None]
        wobble = [s["wobble"] for s in all_stats.values() if s.get("wobble") is not None]

        # Rata-rata seluruh sperma dalam sampel (untuk laporan)
        # np.mean = rata-rata, np.max = nilai terbesar; "if daftar else ..." = pengaman bila daftar kosong
        return {
            "average_speed": float(np.mean(speeds)) if speeds else 0.0, # rata-rata VCL
            "maximum_speed": float(np.max(max_speeds)) if max_speeds else 0.0,
            "average_distance": float(np.mean(distances)) if distances else 0.0,
            "average_track_frames": float(np.mean(observations)) if observations else 0.0,
            "average_straight_line_speed": float(np.mean([stats.get("straight_line_speed", 0.0) for stats in all_stats.values()])), # rata-rata VSL
            "average_linearity": float(np.mean([stats.get("linearity", 0.0) for stats in all_stats.values()])), # rata-rata LIN
            "average_path_speed": float(np.mean(path_speeds)) if path_speeds else None, # rata-rata VAP
            "average_straightness": float(np.mean(straightness)) if straightness else None, # rata-rata STR
            "average_wobble": float(np.mean(wobble)) if wobble else None, # rata-rata WOB
            "straightness_track_count": len(straightness),   # berapa sperma yang punya nilai STR
            "wobble_track_count": len(wobble),               # berapa sperma yang punya nilai WOB
        }
