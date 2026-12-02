"""Paket database CASA-AI.

Paket ini menyediakan koneksi database, model, dan utilitas
untuk sistem asisten laboratorium CASA-AI.

Cara pakai:
    from database import get_connection, get_transaction
    from database.models import UserCreate, ExaminationResponse
    from database.db_connection import execute_query, log_audit_event

Mulai cepat:
    # Inisialisasi database
    python -m database.db_connection init

    # Isi data pengembangan
    python -m database.seeds.seed_data

    # Periksa integritas
    python -m database.db_connection verify
"""

__version__ = "1.0.0"
__author__ = "CASA-AI Development Team"

# Impor fungsi yang sering dipakai agar mudah diakses
from .db_connection import (
    get_connection,
    get_transaction,
    initialize_database,
    execute_query,
    execute_update,
    row_to_dict,
    rows_to_dict_list,
    log_audit_event,
    verify_database
)

# Impor model yang sering dipakai
from .models import (
    UserRole,
    ExaminationStatus,
    AnalysisStatus,
    ReportStatus,
    UserCreate,
    UserResponse,
    PatientCreate,
    PatientResponse,
    ExaminationCreate,
    ExaminationUpdate,
    ExaminationResponse,
    CalibrationProfileCreate,
    CalibrationProfileResponse,
    AnalysisRunResponse,
    ReportResponse
)

__all__ = [
    # Fungsi koneksi
    "get_connection",
    "get_transaction",
    "initialize_database",
    "execute_query",
    "execute_update",
    "row_to_dict",
    "rows_to_dict_list",
    "log_audit_event",
    "verify_database",

    # Enum
    "UserRole",
    "ExaminationStatus",
    "AnalysisStatus",
    "ReportStatus",

    # Model permintaan/respons
    "UserCreate",
    "UserResponse",
    "PatientCreate",
    "PatientResponse",
    "ExaminationCreate",
    "ExaminationUpdate",
    "ExaminationResponse",
    "CalibrationProfileCreate",
    "CalibrationProfileResponse",
    "AnalysisRunResponse",
    "ReportResponse",
]
