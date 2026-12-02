"""Modul koneksi dan pengelolaan database CASA-AI.

Modul ini menyediakan:
- Koneksi SQLite dengan konfigurasi yang tepat
- Inisialisasi database dari berkas skema
- Pemakaian ulang koneksi
- Pengelolaan transaksi
- Fungsi bantu query
"""

import sqlite3
import os
from pathlib import Path
from contextlib import contextmanager
from typing import Optional, List, Dict, Any, Tuple
import json
from datetime import datetime


# Konfigurasi database
DB_DIR = Path(__file__).parent
DB_FILE = DB_DIR / "casa_ai.db"
SCHEMA_FILES = [
    DB_DIR / "schema.sql",
    DB_DIR / "schema_part2.sql"
]


class DatabaseConnection:
    """Mengelola koneksi database SQLite dengan konfigurasi yang tepat."""

    def __init__(self, db_path: Optional[Path] = None):
        """Simpan lokasi berkas database; koneksi dibuat saat dibutuhkan."""
        self.db_path = db_path or DB_FILE
        self._connection: Optional[sqlite3.Connection] = None

    def connect(self) -> sqlite3.Connection:
        """Buka koneksi database dengan konfigurasi yang tepat.

        Returns:
            sqlite3.Connection: Objek koneksi database
        """
        if self._connection is None:
            self._connection = sqlite3.connect(
                str(self.db_path),
                check_same_thread=False,  # Izinkan akses dari banyak thread
                timeout=30.0  # Tunggu hingga 30 detik jika database terkunci
            )

            # Aktifkan constraint foreign key (PENTING)
            self._connection.execute("PRAGMA foreign_keys = ON")

            # Aktifkan mode WAL agar akses bersamaan lebih baik
            self._connection.execute("PRAGMA journal_mode = WAL")

            # Atur row factory agar baris bisa diakses seperti dict
            self._connection.row_factory = sqlite3.Row

        return self._connection

    def close(self):
        """Tutup koneksi database."""
        if self._connection:
            self._connection.close()
            self._connection = None

    def __enter__(self):
        """Masuk context manager: buka koneksi."""
        return self.connect()

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Keluar context manager: commit jika sukses, rollback jika error, lalu tutup."""
        if self._connection:
            if exc_type is None:
                self._connection.commit()
            else:
                self._connection.rollback()
        self.close()


# Instance koneksi global
_db_connection = DatabaseConnection()


def get_connection() -> sqlite3.Connection:
    """Ambil koneksi database (pola singleton).

    Returns:
        sqlite3.Connection: Koneksi database yang aktif
    """
    return _db_connection.connect()


@contextmanager
def get_transaction():
    """Context manager untuk transaksi database.

    Cara pakai:
        with get_transaction() as conn:
            conn.execute("INSERT INTO users (...) VALUES (...)")
            conn.execute("INSERT INTO audit_logs (...) VALUES (...)")
        # Otomatis commit jika sukses, rollback jika terjadi exception
    """
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def initialize_database(force: bool = False) -> bool:
    """Inisialisasi database dari berkas skema.

    Args:
        force: Jika True, hapus database lama lalu buat ulang

    Returns:
        bool: True jika inisialisasi berhasil

    Raises:
        FileNotFoundError: Jika berkas skema tidak ditemukan
        sqlite3.Error: Jika operasi database gagal
    """
    if force and DB_FILE.exists():
        print(f"[WARNING] Dropping existing database: {DB_FILE}")
        DB_FILE.unlink()

    # Cek apakah database sudah diinisialisasi
    if DB_FILE.exists() and not force:
        conn = get_connection()
        cursor = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='users'"
        )
        if cursor.fetchone():
            print(f"[INFO] Database already initialized: {DB_FILE}")
            return True

    print(f"[INFO] Initializing database: {DB_FILE}")

    # Pastikan folder database ada
    DB_DIR.mkdir(parents=True, exist_ok=True)

    # Baca dan jalankan berkas skema
    conn = get_connection()

    for schema_file in SCHEMA_FILES:
        if not schema_file.exists():
            raise FileNotFoundError(f"Schema file not found: {schema_file}")

        print(f"[INFO] Executing schema: {schema_file.name}")

        with open(schema_file, 'r') as f:
            schema_sql = f.read()

        # Jalankan skema (bisa berisi banyak pernyataan)
        conn.executescript(schema_sql)

    conn.commit()

    # Pastikan tabel sudah terbentuk
    cursor = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    )
    tables = [row[0] for row in cursor.fetchall()]

    print(f"[SUCCESS] Database initialized with {len(tables)} tables:")
    for table in tables:
        print(f"  - {table}")

    return True


def execute_query(
    query: str,
    params: Optional[Tuple] = None,
    fetch_one: bool = False
) -> Optional[List[sqlite3.Row]]:
    """Jalankan query SELECT dan kembalikan hasilnya.

    Args:
        query: Query SQL SELECT
        params: Parameter query (opsional)
        fetch_one: Jika True, kembalikan satu baris saja

    Returns:
        Daftar baris (mirip dict), satu baris jika fetch_one=True, atau None
    """
    conn = get_connection()
    cursor = conn.execute(query, params or ())

    if fetch_one:
        return cursor.fetchone()
    return cursor.fetchall()


def execute_update(
    query: str,
    params: Optional[Tuple] = None,
    commit: bool = True
) -> int:
    """Jalankan query INSERT/UPDATE/DELETE.

    Args:
        query: Query SQL
        params: Parameter query (opsional)
        commit: Apakah langsung di-commit

    Returns:
        int: ID baris terakhir yang ditambahkan atau jumlah baris yang terpengaruh
    """
    conn = get_connection()
    cursor = conn.execute(query, params or ())

    if commit:
        conn.commit()

    # Kembalikan lastrowid untuk INSERT, rowcount untuk UPDATE/DELETE
    return cursor.lastrowid if cursor.lastrowid else cursor.rowcount


def row_to_dict(row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
    """Ubah sqlite3.Row menjadi dictionary.

    Args:
        row: Objek sqlite3.Row

    Returns:
        Dictionary, atau None
    """
    if row is None:
        return None
    return dict(row)


def rows_to_dict_list(rows: List[sqlite3.Row]) -> List[Dict[str, Any]]:
    """Ubah daftar sqlite3.Row menjadi daftar dictionary.

    Args:
        rows: Daftar objek sqlite3.Row

    Returns:
        Daftar dictionary
    """
    return [dict(row) for row in rows]


def json_serialize(obj: Any) -> str:
    """Ubah objek Python menjadi string JSON untuk disimpan di database.

    Args:
        obj: Objek Python (dict, list, dan sebagainya)

    Returns:
        String JSON
    """
    return json.dumps(obj, ensure_ascii=False, default=str)


def json_deserialize(json_str: Optional[str]) -> Any:
    """Ubah string JSON dari database menjadi objek Python.

    Args:
        json_str: String JSON dari database

    Returns:
        Objek Python (dict, list, dan sebagainya) atau None
    """
    if json_str is None or json_str == "":
        return None
    return json.loads(json_str)


def verify_database() -> Dict[str, Any]:
    """Periksa integritas database dan kembalikan statistiknya.

    Returns:
        Dictionary berisi statistik database
    """
    conn = get_connection()

    # Hitung jumlah tabel
    cursor = conn.execute(
        "SELECT COUNT(*) FROM sqlite_master WHERE type='table'"
    )
    table_count = cursor.fetchone()[0]

    # Ambil daftar tabel beserta jumlah barisnya
    cursor = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    )
    tables = cursor.fetchall()

    table_stats = {}
    for table_row in tables:
        table_name = table_row[0]
        cursor = conn.execute(f"SELECT COUNT(*) FROM {table_name}")
        row_count = cursor.fetchone()[0]
        table_stats[table_name] = row_count

    # Periksa integritas foreign key
    cursor = conn.execute("PRAGMA foreign_key_check")
    fk_violations = cursor.fetchall()

    return {
        "db_path": str(DB_FILE),
        "db_size_bytes": DB_FILE.stat().st_size if DB_FILE.exists() else 0,
        "table_count": table_count,
        "table_stats": table_stats,
        "foreign_key_violations": len(fk_violations),
        "foreign_keys_enabled": conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    }


# Fungsi bantu untuk pencatatan audit
def log_audit_event(
    actor_id: Optional[int],
    action_type: str,
    description: str,
    target_type: Optional[str] = None,
    target_id: Optional[int] = None,
    actor_email: Optional[str] = None,
    actor_role: Optional[str] = None,
    actor_ip: Optional[str] = None,
    before_state: Optional[Dict] = None,
    after_state: Optional[Dict] = None,
    result: str = "SUCCESS",
    error_message: Optional[str] = None
) -> int:
    """Catat satu kejadian audit ke tabel audit_logs.

    Args:
        actor_id: ID pengguna yang melakukan aksi
        action_type: Jenis aksi (misalnya 'CREATE_PATIENT', 'RUN_ANALYSIS')
        description: Deskripsi yang mudah dibaca
        target_type: Jenis sumber daya target (opsional)
        target_id: ID sumber daya target (opsional)
        actor_email: Email pelaku (salinan saat kejadian)
        actor_role: Peran pelaku (salinan saat kejadian)
        actor_ip: Alamat IP pelaku
        before_state: Keadaan sebelum perubahan (opsional)
        after_state: Keadaan sesudah perubahan (opsional)
        result: Status hasil ('SUCCESS', 'FAILURE', 'UNAUTHORIZED')
        error_message: Pesan error jika hasil bukan SUCCESS

    Returns:
        int: ID entri log audit
    """
    query = """
        INSERT INTO audit_logs (
            actor_id, actor_email, actor_role, actor_ip,
            action_type, target_type, target_id, description,
            before_state, after_state, result, error_message
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """

    params = (
        actor_id,
        actor_email,
        actor_role,
        actor_ip,
        action_type,
        target_type,
        target_id,
        description,
        json_serialize(before_state) if before_state else None,
        json_serialize(after_state) if after_state else None,
        result,
        error_message
    )

    return execute_update(query, params)


if __name__ == "__main__":
    """
    Jalankan modul ini langsung untuk membuat atau memverifikasi database

    Cara pakai:
        python db_connection.py init          # Buat database
        python db_connection.py init --force  # Hapus lalu buat ulang database
        python db_connection.py verify        # Periksa integritas database
    """
    import sys

    if len(sys.argv) < 2:
        print("Usage:")
        print("  python db_connection.py init [--force]")
        print("  python db_connection.py verify")
        sys.exit(1)

    command = sys.argv[1]

    if command == "init":
        force = "--force" in sys.argv
        try:
            initialize_database(force=force)
            print("\n[SUCCESS] Database initialization complete")
        except Exception as e:
            print(f"\n[ERROR] Database initialization failed: {e}")
            sys.exit(1)

    elif command == "verify":
        try:
            stats = verify_database()
            print("\n=== Database Statistics ===")
            print(f"Path: {stats['db_path']}")
            print(f"Size: {stats['db_size_bytes']:,} bytes")
            print(f"Tables: {stats['table_count']}")
            print(f"Foreign Keys: {'ENABLED' if stats['foreign_keys_enabled'] else 'DISABLED'}")
            print(f"FK Violations: {stats['foreign_key_violations']}")
            print("\n=== Table Row Counts ===")
            for table, count in stats['table_stats'].items():
                print(f"  {table:30s}: {count:>6,} rows")
            print("\n[SUCCESS] Database verification complete")
        except Exception as e:
            print(f"\n[ERROR] Database verification failed: {e}")
            sys.exit(1)

    else:
        print(f"Unknown command: {command}")
        sys.exit(1)
