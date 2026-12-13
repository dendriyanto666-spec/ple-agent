"""Lanjutan unduhan dataset dev PLE (google/physical-engineerings-last-exam).

Dibuat ulang 28 Nov 2026 setelah VM restart menghapus /tmp (skrip + log lama hilang).
Disimpan di workspace supaya tahan restart. Melanjutkan dari file yang sudah ada
di dataset/ (12.330 file, 13 direktori tugas saat dibuat) — snapshot_download
melewati file yang sudah ada di dataset/.cache/huggingface/download/.

JANGAN mencetak token/surrogate ke log/laporan.
"""
import sys
import time

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import dynamic_credential_entry
from huggingface_hub import snapshot_download

entry = dynamic_credential_entry("custom.huggingface")
token = str(entry["surrogate"])

for attempt in range(1, 13):
    print(f"PERCOBAAN {attempt}/12", flush=True)
    try:
        p = snapshot_download(
            repo_id="google/physical-engineerings-last-exam",
            repo_type="dataset",
            allow_patterns=["tasks/*"],
            local_dir="/home/hatch/workspace/ple-hackathon/dataset",
            max_workers=32,
            token=token,
        )
        print("SELESAI", p, flush=True)
        break
    except Exception as e:
        print(f"GAGAL percobaan {attempt}: {type(e).__name__}: {e}", flush=True)
        if attempt < 12:
            time.sleep(15)
else:
    print("GAGAL TOTAL", flush=True)
