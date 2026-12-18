<div align="center">

# 🛡️ SysPulse

### Lightweight OS Resource, Process & Storage Guardian

*A unified user-space OS utility combining real-time process/port lifecycle control with a multi-threaded, lock-safe storage deduplication engine.*


![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![psutil](https://img.shields.io/badge/Engine-psutil-2CA02C)
![License](https://img.shields.io/badge/License-MIT-blue)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)

*A unified user-space OS utility with a live web dashboard that demonstrates core
operating-system mechanisms in real time: socket-to-process mapping, process
states & signalling, inode metadata, thread pools with mutex synchronisation,
and parallel speedup benchmarking.*

</div>

---

## ✨ Features

### 🖥️ Tab 1 — Process Guardian
- **Port scanner** — maps every open socket (port/protocol) to its owning PID, PPID, process name and RAM usage via `psutil`
- **Zombie detector** — finds processes stuck in `Z` state and identifies their parent
- **Process termination** — Graceful **SIGTERM** vs Force **SIGKILL** with confirmation guard
- **Live telemetry KPI cards** — CPU %, RAM %, open ports, zombie count

### 💾 Tab 2 — Storage Profiler
- **Duplicate file finder** — size grouping → `(st_dev, st_ino)` hard-link skip → 4 KB partial-hash pre-filter → full MD5 confirmation
- **ThreadPoolExecutor** — 1 / 2 / 4 workers with a mutex-locked shared store
- **Benchmark chart** — wall-clock speedup bar chart proving thread overlap of disk I/O
- **Safe deletion** — frees space with one original kept per duplicate set

---

## 🚀 Quick Start

```bash
git clone https://github.com/TechnicalSamia18/SysPulse-Lightweight-OS-Resource-Process-Storage-Guardian
cd sentinelos

pip install -r requirements.txt

# 1. (one-time) generate the demo dataset — 76 files / ~92 MB with 20 duplicate sets
python create_demo_data.py

# 2. launch the dashboard
streamlit run app.py
```

Then open the browser at the shown URL (default `http://localhost:8501`).

> **Windows tip:** run the terminal as Administrator so port→PID lookups cover system processes.

---

## 📁 Project Structure

| File | Purpose |
| --- | --- |
| `app.py` | Streamlit UI — 2 tabs, live KPI cards, kill/delete buttons, benchmark chart |
| `process_guardian.py` | Port→PID scanner, PPID & RAM enrichment, zombie detector, SIGTERM/SIGKILL |
| `storage_profiler.py` | ThreadPoolExecutor scan, mutex-locked shared state, 4 KB partial hashing, inode filter, benchmark, safe deletion |
| `create_demo_data.py` | Generates `./demo_folder` with duplicates for the live demo |
| `PRD.md` | Product requirements document (FR-1.1 → FR-3.3) |
| `DEV_Guide.md` | Developer walkthrough of the implementation |

---

## 🗺️ Feature → Requirement Map

| PRD ID | Where it lives |
| --- | --- |
| FR-1.1 port/protocol/PID/PPID/name/RAM table | `process_guardian.get_port_table()` → Tab 1 dataframe |
| FR-1.2 zombie (`Z` state) detection with parent | `process_guardian.get_zombies()` → Tab 1 zombie section |
| FR-1.3 SIGTERM (graceful) vs SIGKILL (force) | `process_guardian.kill_process(pid, force)` → Tab 1 buttons |
| FR-1.4 AccessDenied / NoSuchProcess handling | every psutil call is wrapped; UI shows toasts, never crashes |
| FR-2.1 size grouping + `(st_dev, st_ino)` hard-link skip | `storage_profiler._collect_candidates()` |
| FR-2.2 two-stage hashing (4 KB header → full file) | `_partial_hash()` → `_full_hash()` pipeline |
| FR-2.3 ThreadPoolExecutor (1/2/4 workers) + mutex | `DuplicateScanner` with `threading.Lock` |
| FR-2.4 benchmark + safe duplicate deletion | `run_benchmark()`, `delete_duplicates()` → Tab 2 |
| FR-3.1 CPU / RAM / ports / zombies KPI cards | `app.py` header metrics |
| FR-3.2 two-tab interface | `st.tabs` |
| FR-3.3 1 vs 2 vs 4 thread bar chart | Tab 2 benchmark chart |

---

## 🎤 3-Minute Live Demo Script

1. **Telemetry (10 s)** — show the four KPI cards, press 🔄 Refresh.
2. **Ports (30 s)** — Tab 1: point at the socket table; explain that psutil walks `/proc/<pid>/fd` file descriptors to map `laddr.port` → PID.
3. **Kill a process (40 s)** — start a dummy server (`python -m http.server 8099`), find port 8099 in the table, press **Graceful Stop (SIGTERM)**; repeat with **Force Kill (SIGKILL)** after ticking the confirmation box.
4. **Zombies (40 s)** — run the fork snippet shown at the bottom of Tab 1 to create a real zombie; the card count turns red; reap it via the parent.
5. **Duplicates (40 s)** — Tab 2: press **Scan for Duplicates**; show the 20 duplicate sets, then **Delete Duplicate Copies** with confirmation.
6. **Benchmark (30 s)** — press **Benchmark 1 vs 2 vs 4 Threads**; the bar chart shows wall-clock speedup. Explain: hashing releases the GIL during blocking `read()` syscalls, so threads overlap disk waits.

---

## 🧱 Tech Stack

| Layer | Tools |
| --- | --- |
| Language | Python 3.10+ |
| Dashboard | Streamlit |
| System introspection | psutil |
| Concurrency | `concurrent.futures.ThreadPoolExecutor`, `threading.Lock` |
| Hashing | `hashlib` (MD5, streaming reads) |
| Data & charts | pandas, Streamlit native charts |

---

## 🛡️ Safety

- Deletion never touches hard-linked files — identical inodes are skipped at the `(st_dev, st_ino)` stage, and one "original" per duplicate set is kept.
- Kill buttons require explicit confirmation for SIGKILL; every signal call handles `NoSuchProcess` / `AccessDenied` gracefully.

---

## 🙏 Credits

Adapted in part from two open-source reference projects:

- **[killport](https://github.com/dannysepler/killport)** (dannysepler) — the per-process `connections(kind='inet')` loop and `AccessDenied`/`ZombieProcess` exception handling.
- **[twinTrim](https://github.com/Kota-Karthik/twinTrim)** (Kota-Karthik) — the ThreadPoolExecutor + module-level store guarded by `threading.Lock`, and chunked streaming hash reads.

Everything else (PPID/RAM enrichment, zombie scanner, signal separation, inode filter, 4 KB pre-filter, benchmark, dashboard) is new code.

---


