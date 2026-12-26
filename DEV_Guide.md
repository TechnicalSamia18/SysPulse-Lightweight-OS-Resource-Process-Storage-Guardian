# SysPulse Developer Guide

How the project is put together and how to run, test and change it.

## 1. Setup

```bash
pip install -r requirements.txt     # streamlit>=1.46, psutil>=5.9, pandas>=2.0
python create_demo_data.py          # optional: creates ./demo_folder
streamlit run app.py                # http://localhost:8501
```

Tested with Python 3.13, psutil 7.2, Streamlit 1.68 and pandas 3.1 on Windows 11. The hosted copy runs on Streamlit Community Cloud (https://syspulse.streamlit.app/), which redeploys from the GitHub repository.

## 2. Files

| File | Role |
| :--- | :--- |
| `app.py` | Streamlit front end. Sidebar `st.radio` selects one of three pages (Dashboard, Process Guardian, Storage Profiler). Also holds the theme CSS and the KPI cards. |
| `process_guardian.py` | Backend for ports, processes and signals. |
| `storage_profiler.py` | Backend for duplicate detection, threading, benchmark and deletion. |
| `create_demo_data.py` | Writes `./demo_folder` (76 files, 91.7 MB, 20 duplicate sets, seed 42). |
| `.streamlit/config.toml` | `[theme.light]` and `[theme.dark]` colours. |
| `assets/logo.png` | Logo used as page icon and in the sidebar. |
| `requirements.txt` | Dependencies. |

## 3. `process_guardian.py`

| Function | What it does |
| :--- | :--- |
| `get_port_table()` | Walks `psutil.process_iter()`, reads each process's inet connections, and returns one row per (port, protocol, PID) with PPID, name, status and RAM (MB). TCP sockets are kept only in the `LISTEN` state; UDP sockets are kept when their state is NONE/CONN/IDLE. IPv6 sockets are labelled `TCP6` / `UDP6`. The code works with both `connections()` and the newer `net_connections()` names of psutil. |
| `get_zombies()` | Returns processes whose status is `zombie`, with their parent PID. |
| `kill_process(pid, force)` | `force=False` calls `Process.terminate()` (SIGTERM); `force=True` calls `Process.kill()` (SIGKILL). It then waits up to 3 s. Returns `(ok, message)`; `NoSuchProcess`, `AccessDenied` and `TimeoutExpired` are turned into messages. |
| `get_system_stats()` | CPU %, RAM %, port count, zombie count for the KPI cards. |

On Windows both calls end the process the same way, and zombies do not exist.

## 4. `storage_profiler.py`

Pipeline used by `scan_folder(folder, workers)`:

1. `_collect_candidates()`: `os.walk` + `os.stat`. Skips empty files and any `(st_dev, st_ino)` already seen (hard links), then groups paths by size. Sizes with only one file are dropped.
2. **Stage 1**: for each remaining file, `_partial_hash()` = SHA-256 of the first 4096 bytes. Run on a `ThreadPoolExecutor`; results are written to a shared dictionary under a `threading.Lock`. Files whose partial hash is unique within their size group are dropped.
3. **Stage 2**: `_full_hash()` = SHA-256 of the whole file in 128 KB chunks, again on the thread pool. The main thread stores each result in the shared dictionary under the lock.
4. Files with the same full hash are one duplicate set. Paths are sorted and the first is kept as the original.

`run_benchmark(folder)` runs the scan with 1, 2 and 4 workers one after another and returns the times. `delete_duplicates()` removes every copy except the original with `os.remove` (permanent) and returns a per-file result for the table.

`DuplicateScanner` is the class that holds the lock and the shared dictionaries.

## 5. `app.py`

- `page = st.radio(...)` in the sidebar decides which sections are drawn (`show_guardian`, `show_storage`; the Dashboard page draws both).
- KPI cards come from `get_system_stats()`; the small trend line draws the last 30 CPU readings kept in `st.session_state.cpu_hist`.
- **Themes:** colours are CSS variables (`--sp-*`) defined for light and dark. A small script in `components.html` reads the rendered text colour of `.stApp`; if it is light, the page is dark, and `data-sp` on `<html>` is set so the matching variables apply. (`st.context.theme` was not reliable, so it is not used.) The dark palette is the original navy; do not change it.
- Dangerous actions (Force Kill, Delete Duplicate Copies) have a confirmation checkbox that keeps the button disabled until ticked.

## 6. Testing checklist

| # | Check | Expected |
| :--- | :--- | :--- |
| 1 | `python -m py_compile app.py process_guardian.py storage_profiler.py create_demo_data.py` | No errors |
| 2 | `python create_demo_data.py` | `76 files, 91.7 MB`; 20 duplicate sets |
| 3 | Scan `demo_folder` | 20 duplicate sets, 46 extra copies |
| 4 | Benchmark | 1, 2, 4 thread times shown; more threads are usually faster on larger folders |
| 5 | `python -m http.server 8099`, then Graceful Stop on its PID | Process ends, message shown, port disappears after refresh |
| 6 | Force Kill without the tick-box | Button disabled |
| 7 | Kill a PID that does not exist | "no longer exists" message, no crash |
| 8 | Switch Streamlit theme Light / Dark | Palette changes without a reload |

## 7. Changing things safely

- Keep new backend code in the two backend modules; `app.py` should only draw and call them.
- If you change the hashing stages, update the caption on the Storage Profiler page and the tables in `README.md` and `PRD.md`.
- The hosted app cannot see your local folders ("not a folder" there is expected).
- The author pushes to GitHub manually; Streamlit Cloud redeploys after the push.
