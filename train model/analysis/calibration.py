import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


# Kedalaman standar (µm) untuk tiap jenis bilik hitung (counting chamber).
# Jika memilih salah satu jenis ini, kedalaman yang dimasukkan harus sama persis.
CHAMBER_DEPTHS = {"makler": 10.0, "leja": 20.0, "neubauer": 100.0}


class CalibrationSettings(BaseModel):
    """Pengaturan kalibrasi analisis (skala piksel, FPS, bilik, pengenceran, ambang) yang divalidasi Pydantic."""
    # allow_inf_nan=False : tolak nilai tak terhingga / NaN
    # extra="forbid"      : tolak field yang tidak dikenal (mencegah salah ketik nama field)
    model_config = ConfigDict(allow_inf_nan=False, extra="forbid")

    # --- Kalibrasi alat ---
    # gt=0 artinya harus > 0, ge=1 artinya harus >= 1, le=1 artinya harus <= 1
    pixel_scale: float = Field(default=0.8, gt=0)        # µm per piksel: ukuran asli 1 piksel
    fps: float = Field(default=30.0, gt=0)               # frame per detik (dipakai pada mode manual)
    fps_mode: Literal["auto", "manual"] = "auto"         # auto = dari metadata video, manual = diisi analis
    chamber_type: Literal["custom", "makler", "leja", "neubauer"] = "custom"  # jenis bilik hitung
    chamber_depth: float = Field(default=20.0, gt=0)     # kedalaman bilik (µm)
    dilution_factor: float = Field(default=1.0, ge=1)    # faktor pengenceran sampel (1 = tidak diencerkan)

    # --- Ambang klasifikasi motilitas (prototipe, dapat diatur, belum divalidasi klinis) ---
    prog_speed_threshold: float = Field(default=25.0, gt=0)              # VCL minimum Progresif (µm/s)
    prog_linearity_threshold: float = Field(default=0.8, ge=0, le=1)     # LIN minimum Progresif (0-1)
    immotile_speed_threshold: float = Field(default=5.0, ge=0)           # VCL di bawah ini = Imotil (µm/s)

    @model_validator(mode="after")
    def validate_relationships(self):
        """Validasi antar-field: ambang immotil <= ambang progresif dan kedalaman sesuai preset bilik."""
        # Aturan 1: batas imotil tidak boleh lebih tinggi dari batas progresif (contoh salah: IM=30, PR=25)
        if self.immotile_speed_threshold > self.prog_speed_threshold:
            raise ValueError("Ambang immotil tidak boleh melebihi ambang progresif.")
        # Aturan 2: jika memilih bilik standar (Makler/Leja/Neubauer), kedalaman harus sesuai standarnya
        expected_depth = CHAMBER_DEPTHS.get(self.chamber_type)
        if expected_depth is not None and not math.isclose(self.chamber_depth, expected_depth):
            raise ValueError("Kedalaman tidak sesuai preset bilik; pilih bilik custom untuk kedalaman lain.")
        return self

    def concentration(self, count: float, width: int, height: int) -> float:
        """Estimasi konsentrasi (juta/mL) dari jumlah sperma per frame dan volume bidang pandang."""
        # Ide dasar: konsentrasi = jumlah sperma / volume yang terlihat kamera
        if width <= 0 or height <= 0:
            raise ValueError("Dimensi gambar/video harus lebih besar dari nol.")
        # Volume bidang pandang:
        #   luas  = (lebar px x skala) x (tinggi px x skala) = width * height * pixel_scale^2   -> µm²
        #   volume = luas x kedalaman bilik                                                 -> µm³
        #   x 1e-12 untuk mengubah µm³ ke mL (karena 1 mL = 10^12 µm³)
        volume_ml = width * height * self.pixel_scale ** 2 * self.chamber_depth * 1e-12
        if not math.isfinite(volume_ml) or volume_ml <= 0:
            raise ValueError("Volume kalibrasi berada di luar rentang perhitungan.")
        # Konsentrasi = (jumlah sperma x pengenceran) / volume  -> sperma per mL
        # Dibagi 1.000.000 agar satuannya juta/mL. Ini ESTIMASI, perlu tinjauan ahli.
        concentration = count * self.dilution_factor / volume_ml / 1_000_000.0
        if not math.isfinite(concentration):
            raise ValueError("Konsentrasi berada di luar rentang perhitungan.")
        return concentration

    def snapshot(self, width: int, height: int, effective_fps=None, fps_source="not_applicable"):
        """Salinan kalibrasi lengkap yang disimpan bersama hasil agar analisis bisa direproduksi."""
        # Disimpan bersama setiap hasil analisis, sehingga hasil lama tetap bisa ditelusuri
        # walaupun pengaturan kalibrasi diubah di kemudian hari.
        return {
            **self.model_dump(),                 # semua nilai pengaturan di atas
            "configured_fps": self.fps,          # FPS yang diisi di pengaturan
            "fps": effective_fps,                # FPS yang benar-benar dipakai saat analisis
            "fps_source": fps_source,            # asal FPS: "video_metadata" atau "manual"
            "pixel_scale_unit": "um/px",
            "speed_metric": "VCL",               # kecepatan yang dipakai klasifikasi
            "linearity_metric": "LIN",           # linearitas yang dipakai klasifikasi
            "frame_width": width,                # ukuran frame (px), dipakai menghitung volume
            "frame_height": height,
        }
