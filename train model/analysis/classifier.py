"""Mesin aturan klasifikasi motilitas CASA-AI.
Mengelompokkan setiap sperma menjadi Progresif, Non-progresif, atau Immotil
berdasarkan metrik gerak. Murni berbasis aturan, tanpa deep learning.
"""

from typing import Dict, Any

class MotilityClassifier:
    """Pengklasifikasi motilitas berbasis ambang kecepatan (VCL) dan linearitas (LIN)."""
    def __init__(
        self,
        prog_speed_threshold: float = 25.0, # µm/s (atau piksel/s jika belum terkalibrasi)
        prog_linearity_threshold: float = 0.8,
        immotile_speed_threshold: float = 5.0,
    ):
        """Siapkan mesin aturan dengan ambang yang dapat diatur.

        Args:
            prog_speed_threshold: Kecepatan rata-rata minimum agar tergolong Progresif.
            prog_linearity_threshold: Linearitas minimum (0 sampai 1) agar tergolong Progresif.
            immotile_speed_threshold: Kecepatan rata-rata di bawah nilai ini tergolong Immotil.
        """
        self.prog_speed_threshold = prog_speed_threshold
        self.prog_linearity_threshold = prog_linearity_threshold
        self.immotile_speed_threshold = immotile_speed_threshold

    def classify_sperm(self, motion_stats: Dict[str, float]) -> str:
        """Klasifikasikan satu sperma berdasarkan statistik geraknya.
        Mengembalikan: 'Progressive', 'Non-progressive', atau 'Immotile'.
        """
        # Jika lintasan terlalu pendek untuk menghitung kecepatan, anggap Immotil
        if motion_stats.get("movement_duration", 0) <= 0:
            return "Immotile"
            
        speed = motion_stats.get("average_speed", 0.0)
        linearity = motion_stats.get("linearity", 0.0)
        
        # Aturan 1: Immotil
        # Jika hampir tidak bergerak, berarti immotil.
        if speed < self.immotile_speed_threshold:
            return "Immotile"
            
        # Aturan 2: Progresif
        # Jika cukup cepat DAN bergerak relatif lurus
        if speed >= self.prog_speed_threshold and linearity >= self.prog_linearity_threshold:
            return "Progressive"
            
        # Aturan 3: Non-progresif
        # Bergerak (kecepatan >= ambang immotil) tetapi tidak memenuhi KEDUA syarat progresif.
        # Contoh: cepat tetapi berputar di lingkaran kecil (linearitas rendah),
        # atau hanya bergetar di tempat.
        return "Non-progressive"

    def classify_all(self, all_motion_stats: Dict[int, Dict[str, float]]) -> Dict[int, str]:
        """Klasifikasikan semua sperma yang terlacak.
        Mengembalikan { track_id: 'Klasifikasi' }.
        """
        classifications = {}
        for track_id, stats in all_motion_stats.items():
            classifications[track_id] = self.classify_sperm(stats)
        return classifications
        
    def get_summary_statistics(self, classifications: Dict[int, str]) -> Dict[str, Any]:
        """Hitung jumlah dan persentase PR/NP/IM dari seluruh hasil klasifikasi."""
        total = len(classifications)
        if total == 0:
            return {
                "total_sperm": 0,
                "progressive_percent": 0.0,
                "non_progressive_percent": 0.0,
                "immotile_percent": 0.0,
            }
            
        counts = {
            "Progressive": 0,
            "Non-progressive": 0,
            "Immotile": 0
        }
        
        for cls in classifications.values():
            if cls in counts:
                counts[cls] += 1
                
        return {
            "total_sperm": total,
            "progressive_percent": (counts["Progressive"] / total) * 100.0,
            "non_progressive_percent": (counts["Non-progressive"] / total) * 100.0,
            "immotile_percent": (counts["Immotile"] / total) * 100.0,
        }
