"""Pemeriksaan kesesuaian input video dan penguncian kirim ke dokter.

Catatan: tes ini memakai kotak sintetis. Belum ada video negatif (bakteri, leukosit)
untuk membuktikan bahwa ambang benar-benar menyaring objek bukan sperma.
"""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "train model"))
sys.path.insert(0, str(ROOT / "tests"))

from analysis import input_checks  # noqa: E402
from analysis.input_checks import assess_input, summarize_detections  # noqa: E402
from detection_corrections import calculate_result  # noqa: E402
from test_scenarios import ScenarioBase, fake_result  # noqa: E402

FRAME_W, FRAME_H = 640, 480
SHA = "a" * 64
PROFILE = {
    "created_at": "2026-11-11T00:00:00+00:00",
    "model": {"file": "best.pt", "sha256": SHA},
    "box_size": {"per_image_median": {"p1": 0.028, "p50": 0.039, "p99": 0.059}},
    "confidence": {"per_image_median": {"p1": 0.58, "p50": 0.72}},
}
QUALITY_OK = {"valid_track_ids": 12, "total_track_ids": 20, "minimum_track_observations": 15}


def box_of_size(size, x=100, y=100):
    """Kotak persegi dengan metrik ukuran `size` (relatif frame) seperti pada profil."""
    side_w, side_h = size * FRAME_W, size * FRAME_H
    return [x, y, x + side_w, y + side_h]


def frames(size, confidence=0.75, count=3, n_frames=10):
    """Buat data deteksi tiruan: sejumlah kotak berukuran sama di setiap frame."""
    return [[{"box": box_of_size(size, x=20 + 40 * i), "label": "sperm", "confidence": confidence}
             for i in range(count)] for _ in range(n_frames)]


def codes(result):
    """Ambil daftar kode peringatan dari hasil cek input."""
    return [w["code"] for w in result["warnings"]]


class SummarizeTests(unittest.TestCase):
    """Tes ringkasan ukuran dan keyakinan deteksi."""
    def test_median_size_and_confidence(self):
        """Median ukuran kotak dan keyakinan dihitung benar."""
        summary = summarize_detections(frames(0.04, confidence=0.7), FRAME_W, FRAME_H)
        self.assertAlmostEqual(summary["median_box_size"], 0.04, places=6)
        self.assertAlmostEqual(summary["median_confidence"], 0.7, places=6)
        self.assertEqual(summary["detections"], 30)
        self.assertEqual(summary["frames_with_detections"], 10)

    def test_manual_boxes_without_confidence_and_excluded_labels(self):
        """Kotak manual tanpa keyakinan ikut dihitung; label excluded diabaikan."""
        data = [[
            {"box": box_of_size(0.04), "label": "sperm", "confidence": 0.8},
            {"box": box_of_size(0.04, x=200), "label": "sperm"},          # ditambahkan analis
            {"box": box_of_size(0.01, x=300), "label": "excluded", "confidence": 0.3},
        ]]
        summary = summarize_detections(data, FRAME_W, FRAME_H)
        self.assertEqual(summary["detections"], 2)
        self.assertEqual(summary["model_confidences"], 1)
        self.assertAlmostEqual(summary["median_confidence"], 0.8)

    def test_missing_frame_size_is_rejected(self):
        """Ukuran frame yang tidak valid ditolak."""
        with self.assertRaises(ValueError):
            summarize_detections(frames(0.04), 0, FRAME_H)


class AssessTests(unittest.TestCase):
    """Tes penilaian kesesuaian input terhadap profil data latih."""
    def assess(self, data, quality=QUALITY_OK, profile=PROFILE, sha=SHA):
        """Ringkas deteksi lalu nilai terhadap profil."""
        return assess_input(summarize_detections(data, FRAME_W, FRAME_H), quality, profile, sha)

    def test_typical_sperm_video_passes(self):
        """Video sperma yang wajar lolos tanpa peringatan."""
        result = self.assess(frames(0.04, confidence=0.72))
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["warnings"], [])
        self.assertEqual(result["reference"]["box_size_range"], [0.028, 0.059])

    def test_small_objects_like_bacteria_are_flagged(self):
        """Objek terlalu kecil (misalnya bakteri) ditandai."""
        result = self.assess(frames(0.012, confidence=0.72))
        self.assertEqual(result["status"], "needs_review")
        self.assertEqual(codes(result), ["OBJECT_SIZE_OUT_OF_RANGE"])
        self.assertIn("lebih kecil", result["warnings"][0]["message"])

    def test_large_objects_are_flagged(self):
        """Objek terlalu besar ditandai."""
        result = self.assess(frames(0.09, confidence=0.72))
        self.assertIn("lebih besar", result["warnings"][0]["message"])

    def test_range_edges_are_inclusive(self):
        """Batas rentang ukuran bersifat inklusif."""
        self.assertEqual(self.assess(frames(0.028))["status"], "ok")
        self.assertEqual(self.assess(frames(0.059))["status"], "ok")

    def test_low_confidence_is_flagged(self):
        """Keyakinan deteksi rendah ditandai."""
        result = self.assess(frames(0.04, confidence=0.4))
        self.assertEqual(codes(result), ["LOW_DETECTION_CONFIDENCE"])

    def test_no_detections(self):
        """Tidak ada deteksi sperma ditandai."""
        result = self.assess([[] for _ in range(5)])
        self.assertEqual(codes(result), ["NO_SPERM_DETECTED"])

    def test_no_valid_tracks(self):
        """Tidak ada lintasan valid ditandai."""
        quality = {"valid_track_ids": 0, "total_track_ids": 7, "minimum_track_observations": 15}
        result = self.assess(frames(0.04), quality=quality)
        self.assertEqual(codes(result), ["NO_VALID_TRACKS"])

    def test_missing_profile_is_not_silently_ok(self):
        """Profil yang hilang tidak dianggap aman begitu saja."""
        result = self.assess(frames(0.04), profile=None)
        self.assertEqual(result["status"], "needs_review")
        self.assertEqual(codes(result), ["PROFILE_UNAVAILABLE"])

    def test_profile_for_another_model_is_not_used(self):
        """Profil milik model lain tidak dipakai untuk menilai ukuran."""
        result = self.assess(frames(0.012), sha="b" * 64)
        # Ukuran tidak dinilai dengan profil model lain; hanya ketidakcocokan yang dilaporkan
        self.assertEqual(codes(result), ["PROFILE_MODEL_MISMATCH"])
        self.assertIsNone(result["reference"])


class RepositoryProfileTests(unittest.TestCase):
    """Tes profil referensi yang tersimpan di repositori."""
    def test_profile_matches_trained_model(self):
        """Profil yang di-commit harus dibuat dari bobot model yang dipakai aplikasi."""
        model = ROOT / "train model" / "runs" / "train_sperma_undersampled_cepat2" / "weights" / "best.pt"
        profile = input_checks.load_profile()
        self.assertIsNotNone(profile, "analysis/reference_profile.json tidak ditemukan")
        if not model.exists():
            self.skipTest("Bobot model tidak tersedia")
        self.assertEqual(profile["model"]["sha256"], input_checks.model_sha256(model))
        low, high = profile["box_size"]["per_image_median"]["p1"], profile["box_size"]["per_image_median"]["p99"]
        self.assertLess(low, profile["box_size"]["per_image_median"]["p50"])
        self.assertLess(profile["box_size"]["per_image_median"]["p50"], high)


class CorrectionRecomputeTests(unittest.TestCase):
    """Tes cek input dihitung ulang setelah koreksi deteksi."""
    SETTINGS = {"pixel_scale": 0.8, "fps": 30, "fps_mode": "manual", "chamber_type": "custom",
                "chamber_depth": 20, "dilution_factor": 1}

    def test_checks_are_recomputed_from_corrected_boxes(self):
        """Cek input dihitung ulang dari kotak hasil koreksi."""
        original = {**fake_result(), "calibration": {"frame_width": FRAME_W, "frame_height": FRAME_H, "fps": 30},
                    "input_checks": {"status": "needs_review", "warnings": [{"code": "OBJECT_SIZE_OUT_OF_RANGE"}]}}
        corrected = [(i, [{"id": f"b{i}", "box": box_of_size(0.04), "label": "sperm", "track_id": 1, "confidence": 0.75}])
                     for i in range(20)]
        original_load, original_sha = input_checks.load_profile, input_checks.model_sha256
        input_checks.load_profile = lambda path=None: PROFILE
        input_checks.model_sha256 = lambda path: SHA
        try:
            result, _ = calculate_result(original, corrected, self.SETTINGS, model_path="best.pt")
        finally:
            input_checks.load_profile, input_checks.model_sha256 = original_load, original_sha
        self.assertEqual(result["input_checks"]["status"], "ok")

    def test_without_model_path_previous_checks_are_kept(self):
        """Tanpa path model, hasil cek sebelumnya dipertahankan."""
        original = {**fake_result(), "calibration": {"frame_width": FRAME_W, "frame_height": FRAME_H, "fps": 30},
                    "input_checks": {"status": "ok", "warnings": []}}
        result, _ = calculate_result(original, [(0, [])], self.SETTINGS)
        self.assertEqual(result["input_checks"], {"status": "ok", "warnings": []})


WARNING_CHECKS = {
    "status": "needs_review",
    "warnings": [{"code": "OBJECT_SIZE_OUT_OF_RANGE", "message": "Objek lebih kecil dari data latih."}],
}


class SubmitGateScenarios(ScenarioBase):
    """Skenario pengiriman ke dokter saat ada peringatan cek input."""
    def prepared(self, checks):
        """Siapkan pemeriksaan berisi hasil analisis dengan cek input tertentu."""
        self.pipeline_result = {**fake_result(), **({"input_checks": checks} if checks is not None else {})}
        exam_id = self.registered()["id"]
        self.assertEqual(self.receive(exam_id).status_code, 200)
        self.assertEqual(self.macroscopic(exam_id).status_code, 200)
        _, progress = self.analyze(exam_id)
        self.assertTrue(progress.json()["result"]["success"], progress.text)
        return exam_id

    def submit_with(self, exam_id, body):
        """Kirim ke dokter dengan body permintaan tertentu."""
        return self.client.post(f"/api/examinations/{exam_id}/submit", json=body, headers=self.auth("analis@lab.test"))

    def test_warning_blocks_submit_without_acknowledgement(self):
        """Peringatan memblokir pengiriman tanpa konfirmasi."""
        exam_id = self.prepared(WARNING_CHECKS)
        response = self.submit(exam_id)
        self.assertEqual(response.status_code, 409)
        detail = response.json()["detail"]
        self.assertEqual(detail["code"], "INPUT_WARNINGS_UNACKNOWLEDGED")
        self.assertEqual(detail["warnings"][0]["code"], "OBJECT_SIZE_OUT_OF_RANGE")
        self.assertEqual(self.status(exam_id), "IN_PROGRESS")

    def test_acknowledgement_requires_note(self):
        """Konfirmasi wajib disertai catatan yang cukup."""
        exam_id = self.prepared(WARNING_CHECKS)
        response = self.submit_with(exam_id, {"acknowledge_input_warnings": True, "acknowledgement_note": "ok"})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.status(exam_id), "IN_PROGRESS")

    def test_acknowledged_submit_is_recorded(self):
        """Pengiriman dengan konfirmasi tercatat beserta catatannya."""
        exam_id = self.prepared(WARNING_CHECKS)
        note = "Video beranotasi diperiksa, objek adalah sperma."
        response = self.submit_with(exam_id, {"acknowledge_input_warnings": True, "acknowledgement_note": note})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(self.status(exam_id), "PENDING_REVIEW")
        reason = self.db().execute(
            "SELECT reason FROM review_events WHERE examination_id = ? AND event_type = 'SUBMIT_FOR_REVIEW'", (exam_id,)
        ).fetchone()[0]
        self.assertIn("OBJECT_SIZE_OUT_OF_RANGE", reason)
        self.assertIn(note, reason)
        audit = self.audit_rows("SUBMIT_FOR_REVIEW")[-1]
        after = json.loads(audit[7])
        self.assertEqual(after["acknowledged_warnings"], ["OBJECT_SIZE_OUT_OF_RANGE"])
        self.assertEqual(after["acknowledgement_note"], note)

    def test_clean_analysis_submits_without_acknowledgement(self):
        """Analisis tanpa peringatan bisa dikirim tanpa konfirmasi."""
        exam_id = self.prepared({"status": "ok", "warnings": []})
        self.assertEqual(self.submit(exam_id).status_code, 200)

    def test_legacy_analysis_without_checks_is_not_blocked(self):
        """Analisis lama tanpa data cek input tidak diblokir."""
        exam_id = self.prepared(None)
        self.assertEqual(self.submit(exam_id).status_code, 200)
        after = json.loads(self.audit_rows("SUBMIT_FOR_REVIEW")[-1][7])
        self.assertEqual(after["input_check_status"], "not_available")


if __name__ == "__main__":
    unittest.main()
