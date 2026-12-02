def sperm_class_ids(class_names):
    """Ambil ID kelas sperma tunggal dari nama kelas model (cluster dan debris dikecualikan).

    Memunculkan ValueError jika model tidak punya kelas sperma individual.

    Contoh:
        masuk : {0: "sperm", 1: "cluster", 2: "debris"}   (dari model.names di tracker.py)
        keluar: [0]                                       (hanya kelas sperm)

    Hasilnya dipakai tracker.py untuk:
        - model.track(classes=...)   -> YOLO hanya mengeluarkan kotak kelas sperm
        - _capture_detection_counts  -> hanya kotak sperm yang dihitung per frame
    """
    # Samakan bentuk data menjadi pasangan (nomor_kelas, nama_kelas).
    # Nama kelas bisa berupa dictionary {0: "sperm", ...} -> pakai .items()
    # atau list ["sperm", ...] -> pakai enumerate() agar nomornya ikut terbawa.
    entries = class_names.items() if isinstance(class_names, dict) else enumerate(class_names)

    # Saring kelas satu per satu (list comprehension = perulangan for yang ditulis ringkas).
    # Sebuah kelas DIAMBIL hanya jika ketiga syarat terpenuhi:
    class_ids = [
        int(class_id)                              # simpan nomor kelasnya sebagai angka
        for class_id, name in entries              # cek setiap pasangan (nomor, nama)
        if "sperm" in str(name).lower()            # 1) namanya mengandung kata "sperm" (huruf kecil semua)
        and "cluster" not in str(name).lower()     # 2) bukan gerombolan, mis. "sperm cluster" tetap dibuang
        and "debris" not in str(name).lower()      # 3) bukan debris/pinhead
    ]

    # Pengaman: jika tidak ada satu pun kelas sperma (mis. salah memasang model),
    # hentikan analisis dengan pesan jelas, daripada diam-diam menghasilkan 0 sperma.
    if not class_ids:
        raise ValueError("Model tidak memiliki kelas sperma individual; analisis tidak dapat dilanjutkan.")
    return class_ids
