"""
SentinelOS - Demo Data Generator
=================================
Creates ./demo_folder with ~60 files (about 25 MB) arranged for a perfect
live demo: a handful of UNIQUE random payloads, each copied 3-4 times under
different names and subfolders, plus genuinely unique filler files.

Safe by design: everything happens inside ./demo_folder, nothing touches
user documents or system files. Run it right before the presentation so the
benchmark scan finishes in under 5 seconds (PRD non-functional requirement).
"""

from __future__ import annotations

import os
import random

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo_folder")

SUBDIRS = ["", "downloads", "projects", "backup", "projects/src"]
# (number_of_unique_payloads, copies_of_each, size_range_bytes)
PLAN = [
    (6, 4, (2 * 1024 * 1024, 3 * 1024 * 1024)),   # 6 payloads ~2-3 MB, copied 4x
    (6, 3, (1 * 1024 * 1024, 2 * 1024 * 1024)),   # 6 payloads ~1-2 MB, copied 3x
    (8, 3, (64 * 1024, 256 * 1024)),              # 8 small payloads, copied 3x
]
UNIQUE_FILLER = 10  # files with no duplicate at all


def create_demo_data() -> None:
    rng = random.Random(42)  # deterministic: same demo data every run
    os.makedirs(FOLDER, exist_ok=True)
    for sub in SUBDIRS:
        os.makedirs(os.path.join(FOLDER, sub), exist_ok=True)

    made = 0
    seq = 0  # global counter -> unique filenames, no accidental overwrite
    for payloads, copies, (lo, hi) in PLAN:
        for i in range(payloads):
            seq += 1
            payload = rng.randbytes(rng.randint(lo, hi))  # identical content
            for c in range(copies):
                sub = rng.choice(SUBDIRS)
                name = f"report_{seq:02d}_copy{c}.bin"
                with open(os.path.join(FOLDER, sub, name), "wb") as fh:
                    fh.write(payload)
                made += 1

    for i in range(UNIQUE_FILLER):
        sub = rng.choice(SUBDIRS)
        with open(os.path.join(FOLDER, sub, f"unique_{i}.dat"), "wb") as fh:
            fh.write(rng.randbytes(rng.randint(64 * 1024, 256 * 1024)))
        made += 1

    total_mb = sum(
        os.stat(os.path.join(r, f)).st_size
        for r, _d, fs in os.walk(FOLDER) for f in fs
    ) / (1024 * 1024)
    print(f"OK: {made} files, {total_mb:.1f} MB in {FOLDER}")
    print("Duplicates: 6 sets x 4 copies, 6 sets x 3 copies, 8 sets x 3 copies")
    print("Run 'streamlit run app.py' and scan ./demo_folder in Tab 2.")


if __name__ == "__main__":
    create_demo_data()
