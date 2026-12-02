from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
import shutil
import os
import sys
from pathlib import Path
import uuid
from typing import Literal, Optional
from pydantic import ValidationError
from dotenv import load_dotenv

# Muat rahasia lokal dari backend/.env (diabaikan git). Variabel lingkungan sistem tetap diutamakan.
load_dotenv(Path(__file__).with_name(".env"), override=False)

# Tambahkan folder train model ke sys.path agar pipeline bisa diimpor
TRAIN_MODEL_DIR = Path(__file__).parent.parent / "train model"
sys.path.append(str(TRAIN_MODEL_DIR))

from analysis.calibration import CalibrationSettings
from calibration_store import load_calibration, save_calibration

def make_serializable(obj):
    """Ubah tipe NumPy dan sejenisnya secara rekursif menjadi tipe Python yang bisa di-JSON-kan."""
    if isinstance(obj, dict):
        return {str(k): make_serializable(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [make_serializable(v) for v in obj]
    elif hasattr(obj, 'tolist'):
        return make_serializable(obj.tolist())
    elif hasattr(obj, 'item'):
        return obj.item()
    return obj

try:
    from pipeline import run_pipeline
except ImportError as e:
    print(f"Error importing pipeline: {e}")
    # Sediakan pengganti sementara untuk pengembangan jika impor gagal
    def run_pipeline(*args, **kwargs):
        """Pengganti pipeline jika modul pipeline gagal diimpor; selalu memunculkan error."""
        raise RuntimeError("Pipeline module not found.")

# Hanya video yang diterima: motilitas membutuhkan gerak antarframe, jadi foto tidak dapat dianalisis.
VIDEO_EXTENSIONS = {".mp4", ".m4v", ".mov", ".avi", ".mkv", ".webm"}
# Tanda awal berkas gambar umum (JPEG, PNG, GIF, BMP, TIFF); WebP diperiksa terpisah
IMAGE_SIGNATURES = (b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n", b"GIF87a", b"GIF89a", b"BM", b"II*\x00", b"MM\x00*")
VIDEO_ONLY_MESSAGE = ("Hanya file video yang dapat dianalisis (.mp4, .mov, .avi, .mkv, .webm). "
                      "Foto tidak didukung karena motilitas memerlukan rekaman gerak.")


def max_video_upload_bytes() -> int:
    """Batas ukuran video; bisa diatur lewat MAX_VIDEO_UPLOAD_MB (bawaan 500 MB)."""
    try:
        megabytes = float(os.environ.get("MAX_VIDEO_UPLOAD_MB", "500"))
    except ValueError:
        megabytes = 500.0
    return int(max(megabytes, 1) * 1024 * 1024)


def validated_video_suffix(upload: UploadFile) -> str:
    """Menolak berkas yang bukan video berdasarkan ekstensi, tipe konten, dan isi awal berkas.
    Isi diperiksa agar foto yang diganti namanya menjadi .mp4 tetap ditolak.
    Berkas kosong dan berkas melebihi batas ukuran juga ditolak sebelum disimpan."""
    suffix = Path(upload.filename or "").suffix.lower()
    if suffix not in VIDEO_EXTENSIONS or (upload.content_type or "").lower().startswith("image/"):
        raise HTTPException(status_code=422, detail=VIDEO_ONLY_MESSAGE)
    upload.file.seek(0, os.SEEK_END)
    size = upload.file.tell()
    upload.file.seek(0)
    if size == 0:
        raise HTTPException(status_code=422, detail="Berkas video kosong. Pilih rekaman video yang berisi gambar.")
    limit = max_video_upload_bytes()
    if size > limit:
        raise HTTPException(status_code=413, detail=f"Ukuran video melebihi batas {limit // (1024 * 1024)} MB.")
    head = upload.file.read(16)
    upload.file.seek(0)
    if head.startswith(IMAGE_SIGNATURES) or (head[:4] == b"RIFF" and head[8:12] == b"WEBP"):
        raise HTTPException(status_code=422, detail=VIDEO_ONLY_MESSAGE)
    return suffix

app = FastAPI(title="CASA-AI API")

from auth_routes import router as auth_router, require_roles, sign_output_url, verify_output_url
from database.db_connection import log_audit_event
app.include_router(auth_router)
from examinations_routes import router as examinations_router, patients_router, check_analysis_target, persist_video_analysis, discard_video_analysis
app.include_router(examinations_router)
app.include_router(patients_router)
from examinations_routes import ensure_queue_columns
ensure_queue_columns()
from review_routes import router as review_router
app.include_router(review_router)
from reports_routes import router as reports_router
app.include_router(reports_router)
from admin_routes import router as admin_router
app.include_router(admin_router)
from dashboard_routes import router as dashboard_router
app.include_router(dashboard_router)
from correction_routes import router as correction_router, capture_annotations, register_analysis
app.include_router(correction_router)
from detection_routes import router as detection_router
app.include_router(detection_router)
from assistant_routes import router as assistant_router
app.include_router(assistant_router)

# Aktifkan CORS untuk frontend
def cors_allowed_origins() -> list[str]:
    """Alamat frontend yang boleh memanggil API, dipisah koma lewat CORS_ALLOWED_ORIGINS.
    Bawaan: server pengembangan Vite. Tambahkan alamat lain, mis. http://192.168.1.10:5173."""
    raw = os.environ.get("CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    return [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]


# Autentikasi memakai header Authorization (bukan cookie), jadi kredensial lintas asal tidak diperlukan
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_allowed_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

UPLOAD_DIR = Path(__file__).resolve().parent / "uploads"
OUTPUT_DIR = Path(__file__).resolve().parent / "outputs"
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# Sajikan folder outputs agar video bisa diputar di frontend

@app.get("/outputs/{file_name}")
async def get_output_file(
    file_name: str,
    uid: Optional[int] = None,
    exp: Optional[int] = None,
    sig: Optional[str] = None,
):
    """Hasil video/gambar analisis: hanya lewat URL bertanda tangan milik analis atau dokter."""
    user = verify_output_url(file_name, uid, exp, sig)
    if user["role"] not in ("ANALYST", "PHYSICIAN"):
        raise HTTPException(status_code=403, detail="Peran Anda tidak memiliki akses ke berkas ini.")
    safe_name = Path(file_name).name
    file_path = OUTPUT_DIR / safe_name
    if safe_name != file_name or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Berkas tidak ditemukan.")
    return FileResponse(file_path)


def read_calibration():
    """Baca kalibrasi tersimpan; 500 jika berkas tidak bisa dibaca."""
    try:
        return load_calibration()
    except (OSError, ValueError) as error:
        raise HTTPException(status_code=500, detail="Tidak dapat membaca konfigurasi kalibrasi tersimpan.") from error


@app.get("/api/calibration", response_model=CalibrationSettings)
async def get_calibration(user: dict = Depends(require_roles("ANALYST", "SUPER_ADMIN"))):
    """Endpoint baca kalibrasi bawaan."""
    return read_calibration()


@app.put("/api/calibration", response_model=CalibrationSettings)
async def update_calibration(settings: CalibrationSettings, user: dict = Depends(require_roles("SUPER_ADMIN"))):
    """Endpoint ubah kalibrasi bawaan (hanya Super Admin), tercatat di audit."""
    try:
        previous = load_calibration().model_dump()
    except (OSError, ValueError):
        previous = None
    try:
        saved = save_calibration(settings)
    except OSError as error:
        raise HTTPException(status_code=500, detail="Konfigurasi kalibrasi gagal disimpan di server.") from error
    current = saved.model_dump()
    changed = sorted(key for key, value in current.items() if previous is None or previous.get(key) != value)
    log_audit_event(
        actor_id=user["id"],
        action_type="UPDATE_CALIBRATION",
        description=f"Profil kalibrasi disimpan. Nilai berubah: {', '.join(changed) or 'tidak ada'}",
        target_type="calibration",
        actor_email=user.get("email"),
        actor_role=user.get("role"),
        before_state=previous,
        after_state=current,
    )
    return saved


def audit_analysis(*, user, examination_id, task_id, model_path, conf_thres, calibration, kind, run_id=None, error=None):
    """Mencatat hasil sebuah analisis (berhasil atau gagal). Kegagalan mencatat tidak boleh menggagalkan analisis."""
    try:
        ok = error is None
        log_audit_event(
            actor_id=user["id"],
            action_type="RUN_ANALYSIS",
            description=(f"Analisis {kind} selesai" if ok else f"Analisis {kind} gagal") + f" (tugas {task_id[:8]})",
            target_type="examination" if examination_id is not None else "analysis",
            target_id=examination_id,
            actor_email=user.get("email"),
            actor_role=user.get("role"),
            after_state={
                "task_id": task_id, "run_id": run_id, "model": Path(model_path).name,
                "conf_thres": conf_thres, "calibration": calibration.model_dump(),
            },
            result="SUCCESS" if ok else "FAILURE",
            error_message=None if ok else str(error)[:300],
        )
    except Exception:
        import traceback
        traceback.print_exc()


def audit_upload(*, user, examination_id, task_id, path, kind):
    """Mencatat unggahan media. Nama berkas asli dari klien sengaja tidak disimpan di log."""
    size = path.stat().st_size
    log_audit_event(
        actor_id=user["id"],
        action_type="UPLOAD_MEDIA",
        description=f"{kind.capitalize()} diunggah untuk analisis (tugas {task_id[:8]}, {size} byte)",
        target_type="examination" if examination_id is not None else "analysis",
        target_id=examination_id,
        actor_email=user.get("email"),
        actor_role=user.get("role"),
        after_state={"task_id": task_id, "extension": path.suffix.lower(), "size_bytes": size},
    )


def analysis_calibration(
    pixel_scale: Optional[float] = Form(None),
    fps: Optional[float] = Form(None),
    fps_mode: Optional[Literal["auto", "manual"]] = Form(None),
    chamber_type: Optional[Literal["custom", "makler", "leja", "neubauer"]] = Form(None),
    chamber_depth: Optional[float] = Form(None),
    dilution_factor: Optional[float] = Form(None),
    prog_speed_threshold: Optional[float] = Form(None),
    prog_linearity_threshold: Optional[float] = Form(None),
    immotile_speed_threshold: Optional[float] = Form(None),
):
    """Gabungkan kalibrasi tersimpan dengan nilai yang dikirim analis untuk satu analisis."""
    settings = read_calibration().model_dump()
    overrides = {
        "pixel_scale": pixel_scale,
        "fps": fps,
        "fps_mode": fps_mode,
        "chamber_type": chamber_type,
        "chamber_depth": chamber_depth,
        "dilution_factor": dilution_factor,
        "prog_speed_threshold": prog_speed_threshold,
        "prog_linearity_threshold": prog_linearity_threshold,
        "immotile_speed_threshold": immotile_speed_threshold,
    }
    if chamber_type is None and chamber_depth is not None and chamber_depth != settings["chamber_depth"]:
        overrides["chamber_type"] = "custom"
    if fps_mode is None and fps is not None:
        overrides["fps_mode"] = "manual"
    settings.update({key: value for key, value in overrides.items() if value is not None})
    try:
        return CalibrationSettings.model_validate(settings)
    except ValidationError as error:
        raise HTTPException(status_code=422, detail=error.errors(include_context=False, include_input=False)) from error


def trained_model_path():
    """Cari bobot model hasil training (best.pt) yang tersedia."""
    candidates = [
        TRAIN_MODEL_DIR / "runs" / "train_sperma_undersampled_cepat2" / "weights" / "best.pt",
        TRAIN_MODEL_DIR / "runs" / "train" / "weights" / "best.pt",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    raise HTTPException(status_code=503, detail="Bobot model sperma terlatih tidak ditemukan. Analisis tidak dijalankan dengan model generik.")

# Penyimpanan untuk tugas latar belakang
PROGRESS_STORE = {}
RESULT_STORE = {}
TASK_OWNERS = {}

def process_video_task(
    task_id: str, 
    video_path: str, 
    model_path: str, 
    output_dir: str, 
    conf_thres: float,
    calibration: CalibrationSettings,
    examination_id: Optional[int] = None,
    actor_id: Optional[int] = None,
    actor: Optional[dict] = None
):
    """Tugas latar belakang: jalankan pipeline untuk satu video lalu simpan hasilnya."""
    actor = actor or {"id": actor_id}
    try:
        def progress_callback(frame_idx, total_frames):
            """Simpan progres pemrosesan (frame ke berapa dari total)."""
            PROGRESS_STORE[task_id] = {"status": "processing", "frame": frame_idx, "total_frames": total_frames}
            
        with capture_annotations(task_id) as (annotations_path, capture):
            full_data, output_video_path, heatmap_path = run_pipeline(
                video_path=video_path,
                model_path=model_path,
                output_dir=output_dir,
                conf_thres=conf_thres,
                progress_callback=progress_callback,
                annotation_callback=capture,
                **calibration.model_dump()
            )

        full_data = make_serializable(full_data)
        
        video_filename = Path(output_video_path).name
        video_url = sign_output_url(video_filename, actor_id)
        
        heatmap_filename = Path(heatmap_path).name
        heatmap_url = sign_output_url(heatmap_filename, actor_id)
        
        run_id = None
        if examination_id is not None:
            run_id = persist_video_analysis(
                examination_id=examination_id,
                actor_id=actor_id,
                source_path=video_path,
                output_video_path=output_video_path,
                heatmap_path=heatmap_path,
                data=full_data,
                calibration=calibration.model_dump(),
                model_path=model_path,
                conf_thres=conf_thres,
            )

        try:
            register_analysis(task_id, actor_id, video_path, annotations_path, full_data, output_video_path, heatmap_path,
                              calibration.model_dump(), model_path, conf_thres, examination_id, run_id)
        except Exception:
            # Hasil sudah tersimpan tetapi tugas gagal: batalkan agar tidak bisa dikirim ke dokter
            if run_id is not None:
                discard_video_analysis(run_id)
            raise

        RESULT_STORE[task_id] = {
            "success": True,
            "analysis_id": task_id,
            "revision": 0,
            "data": full_data,
            "video_url": video_url,
            "heatmap_url": heatmap_url
        }
        audit_analysis(user=actor, examination_id=examination_id, task_id=task_id, model_path=model_path,
                       conf_thres=conf_thres, calibration=calibration, kind="video", run_id=run_id)
    except Exception as e:
        import traceback
        traceback.print_exc()
        audit_analysis(user=actor, examination_id=examination_id, task_id=task_id, model_path=model_path,
                       conf_thres=conf_thres, calibration=calibration, kind="video", error=e)
        RESULT_STORE[task_id] = {
            "success": False,
            "error": str(e)
        }

@app.post("/api/analyze")
async def analyze_video(
    background_tasks: BackgroundTasks,
    video: UploadFile = File(...),
    conf_thres: float = Form(0.25, gt=0, le=1, allow_inf_nan=False),
    calibration: CalibrationSettings = Depends(analysis_calibration),
    examination_id: Optional[int] = Form(None),
    user: dict = Depends(require_roles("ANALYST"))
):
    """Endpoint unggah dan analisis video: validasi berkas lalu jalankan analisis di latar belakang."""
    try:
        suffix = validated_video_suffix(video)
        if examination_id is not None:
            check_analysis_target(examination_id, user)
        task_id = str(uuid.uuid4())
        model_path = trained_model_path()
        
        # Save uploaded video; ekstensi diambil dari daftar yang diizinkan, bukan langsung dari klien
        video_path = UPLOAD_DIR / f"{task_id}{suffix}"
        with open(video_path, "wb") as buffer:
            shutil.copyfileobj(video.file, buffer)
            
        audit_upload(user=user, examination_id=examination_id, task_id=task_id, path=video_path, kind="video")
        TASK_OWNERS[task_id] = user["id"]
        PROGRESS_STORE[task_id] = {"status": "starting", "frame": 0}
        
        background_tasks.add_task(
            process_video_task,
            task_id=task_id,
            video_path=str(video_path),
            model_path=model_path,
            output_dir=str(OUTPUT_DIR),
            conf_thres=conf_thres,
            calibration=calibration,
            examination_id=examination_id,
            actor_id=user["id"],
            actor=user
        )
        
        return JSONResponse(content={"task_id": task_id})
        
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/progress/{task_id}")
async def get_progress(task_id: str, user: dict = Depends(require_roles("ANALYST"))):
    """Endpoint progres analisis; hanya pemilik tugas yang boleh melihat."""
    if TASK_OWNERS.get(task_id) != user["id"]:
        raise HTTPException(status_code=404, detail="Task not found")
    if task_id in RESULT_STORE:
        result = RESULT_STORE[task_id]
        # Bersihkan dengan aman
        PROGRESS_STORE.pop(task_id, None)
        RESULT_STORE.pop(task_id, None)
        TASK_OWNERS.pop(task_id, None)
        return JSONResponse(content={"status": "completed", "result": result})

    if task_id in PROGRESS_STORE:
        return JSONResponse(content=PROGRESS_STORE[task_id])
        
    raise HTTPException(status_code=404, detail="Task not found")

# Memicu reload uvicorn

# Memicu reload uvicorn 2

# Memicu reload uvicorn 3

# Memicu reload uvicorn 4

# Memicu reload uvicorn 5

# Memicu reload uvicorn 6

# Memicu reload uvicorn 7
