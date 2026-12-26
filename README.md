<div align="center">

<img src="assets/logo.png" alt="SysPulse logo" width="220">

# SysPulse

### Intelligent System Monitoring & Threat Detection

**SysPulse: OS Process, Port & Multi-Threaded Storage Guardian**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![psutil](https://img.shields.io/badge/Engine-psutil-2CA02C)
![License](https://img.shields.io/badge/License-MIT-blue)

*A user-space OS utility with a live web dashboard. It shows how a few core
operating-system ideas work in practice: sockets and process IDs, process
states and signals, file metadata (inodes), thread pools with a mutex, and
the speed-up gained from multithreading.*

**Live app:** https://syspulse.streamlit.app/

</div>

---

## Features

### Dashboard
- Four live KPI cards: CPU %, RAM %, open ports, zombie processes (with a small CPU trend line)
- Overview of the system plus both tools on one page
- Light and dark themes (follows the Streamlit theme menu)

### Process Guardian
- **Port scanner**: lists every listening TCP/UDP socket with its port, protocol, PID, parent PID (PPID), process name, status and RAM use (via `psutil`)
- **Zombie detector**: finds processes in the zombie state and shows their parent
- **Process termination**: Graceful Stop (`SIGTERM`) or Force Kill (`SIGKILL`, needs a confirmation tick-box)
- Errors such as `AccessDenied` and `NoSuchProcess` are caught and shown as messages; the app does not crash

### Storage Profiler
- **Duplicate file finder** in stages: group by size, skip files with the same `(st_dev, st_ino)` (hard links), hash the first 4 KB, then hash the full file with SHA-256
- **ThreadPoolExecutor** with 1, 2 or 4 worker threads; shared results are protected by a `threading.Lock`
- **Benchmark**: runs the same scan with 1, 2 and 4 threads and draws a bar chart of the time taken
- **Deletion of duplicates**: keeps one copy of each duplicate set and deletes the rest (permanent, needs a confirmation tick-box)

---

## Quick Start

```bash
git clone https://github.com/TechnicalSamia18/SysPulse-Lightweight-OS-Resource-Process-Storage-Guardian.git
cd SysPulse-Lightweight-OS-Resource-Process-Storage-Guardian

pip install -r requirements.txt

# 1. (optional) create the demo dataset: 76 files, about 92 MB, 20 duplicate sets
python create_demo_data.py

# 2. start the dashboard
streamlit run app.py
```

Open the address shown in the terminal (default `http://localhost:8501`).

> **Note:** The app shows the machine it runs on. On the hosted version
> (Streamlit Community Cloud) that is the cloud server, not your own computer,
> so it cannot scan folders on your PC. To scan your own folders, run it locally.
>
> Some processes are protected by the operating system. Port and process
> details for them may be missing unless the app is started with higher privileges.

---

## Project Structure

| File | Purpose |
| --- | --- |
| `app.py` | Streamlit interface: sidebar with 3 pages, KPI cards, tables, buttons, benchmark chart, themes |
| `process_guardian.py` | Port-to-PID table, zombie detection, SIGTERM / SIGKILL, system statistics |
| `storage_profiler.py` | Folder scan, size and inode filter, partial and full SHA-256 hashing, thread pool, benchmark, deletion |
| `create_demo_data.py` | Creates `./demo_folder` with known duplicates for testing |
| `requirements.txt` | Python dependencies (`streamlit>=1.46`, `psutil>=5.9`, `pandas>=2.0`) |
| `.streamlit/config.toml` | Light and dark theme colours |
| `assets/logo.png` | Project logo |
| `PRD.md` | Product requirements (FR-1.1 to FR-3.3) |
| `DEV_Guide.md` | How the code works, for developers |

---

## Requirement to Code Map

| ID | Where it is implemented |
| --- | --- |
| FR-1.1 ports with PID, PPID, name, RAM | `process_guardian.get_port_table()` |
| FR-1.2 zombie detection with parent | `process_guardian.get_zombies()` |
| FR-1.3 SIGTERM vs SIGKILL | `process_guardian.kill_process(pid, force)` |
| FR-1.4 AccessDenied / NoSuchProcess handling | psutil calls are wrapped in `try/except`; the UI shows a message |
| FR-2.1 size grouping and inode (hard-link) skip | `storage_profiler._collect_candidates()` |
| FR-2.2 two-stage hashing (4 KB, then full) | `_partial_hash()` and `_full_hash()` |
| FR-2.3 thread pool (1/2/4) with mutex | `DuplicateScanner` with `threading.Lock` |
| FR-2.4 benchmark and deletion | `run_benchmark()`, `delete_duplicates()` |
| FR-3.1 CPU / RAM / ports / zombies cards | KPI cards in `app.py` |
| FR-3.2 separate pages for the two tools | sidebar `st.radio` in `app.py` (Dashboard, Process Guardian, Storage Profiler) |
| FR-3.3 1 vs 2 vs 4 thread chart | `st.bar_chart` on the Storage Profiler page |

---

## Demo Steps

1. **Dashboard**: look at the four KPI cards and press Refresh.
2. **Ports**: open *Process Guardian* and look at the socket table.
3. **Stop a process**: start a test server (`python -m http.server 8099`), find port 8099 in the table, select its PID and press *Graceful Stop*. Repeat with *Force Kill* after ticking the confirmation box.
4. **Zombies**: the page shows a short Linux/macOS snippet that creates a zombie. Zombie processes do not exist on Windows, so the list stays empty there.
5. **Duplicates**: run `python create_demo_data.py`, open *Storage Profiler*, scan `demo_folder` (expected: 76 files, 20 duplicate sets, 46 extra copies).
6. **Benchmark**: press *Benchmark 1 vs 2 vs 4 Threads* and read the bar chart.

---

## Tech Stack

| Layer | Tools |
| --- | --- |
| Language | Python 3.10+ |
| Dashboard | Streamlit |
| System information | psutil |
| Concurrency | `concurrent.futures.ThreadPoolExecutor`, `threading.Lock` |
| Hashing | `hashlib` (SHA-256, streamed in chunks) |
| Data and charts | pandas, Streamlit charts |

---

## Safety

- Hard-linked files (same device and inode) are skipped, and one original of every duplicate set is always kept.
- Deleting duplicates and force-killing a process both need a confirmation tick-box. Deletion is permanent (files do not go to the Recycle Bin).
- Process signals handle `NoSuchProcess`, `AccessDenied` and timeouts and report them as messages.

---

## Team

Course: Operating Systems, Batch CS 24 B. Instructor: Kiran Jabeen.

| Name | Reg. No. |
| --- | --- |
| Samia Rehman | F24605109 |
| Amna Zainab Malik | F24605112 |
| Amna Faisal | F24605097 |
| Urooj Bibi | F24605067 |

Released under the MIT License (see `LICENSE`).
