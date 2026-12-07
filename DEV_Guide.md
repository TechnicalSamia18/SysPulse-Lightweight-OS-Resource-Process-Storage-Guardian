# SysPulse Development & Integration Guide

## 1. What Is Inside Your Two Downloaded ZIPs

### ZIP 1: `twinTrim-main.zip` (`Kota-Karthik/twinTrim`)
This is a CLI-based multi-threaded duplicate file remover written in Python.
- **What is inside:**
  - `twinTrim/main.py` — CLI entry point using `click` and `beaupy` (terminal menus).
  - `twinTrim/utils/` or core modules — Contains `AllFileMetadata` / `FileMetadata` classes, `concurrent.futures.ThreadPoolExecutor` worker logic, `threading.Lock` for thread-safe dictionary updates, and MD5 hashing.
- **What to KEEP / ADAPT:**
  - Copy the core idea of grouping files by size first, spawning a `ThreadPoolExecutor`, and guarding shared results with `threading.Lock()`.
- **What to IGNORE:**
  - Ignore `click`, `beaupy`, `tqdm`, `poetry` (`pyproject.toml`), and its automatic CLI deletion prompts—Streamlit replaces all of its terminal UI.

### ZIP 2: `killport-main.zip` (`dannysepler/killport`)
This is a lightweight Python CLI tool for killing processes listening on specific ports.
- **What is inside:**
  - `killport/__init__.py` (or `killport.py`) — Uses `psutil.net_connections()` to match a local port number (`laddr.port`) to a `pid`, then calls `psutil.Process(pid).terminate()` / `.kill()`.
- **What to KEEP / ADAPT:**
  - Copy the `psutil.net_connections()` port-to-PID mapping loop and exception handling (`psutil.NoSuchProcess`, `psutil.AccessDenied`).
- **What to IGNORE:**
  - Ignore its `argparse`/`click` CLI wrapper and setup packaging files—you are exposing this via Streamlit buttons instead.

---

## 2. What Is NOT in the ZIPs (What You Will Build)

To turn these two CLI snippets into a unified, presentation-ready OS project, you will write **4 clean Python files** in your own project folder:

| File to Create | Purpose | New OS Features Added Beyond the ZIPs |
| :--- | :--- | :--- |
| **`process_guardian.py`** | Backend for Tab 1 | • Lists **all** active ports (not just one port typed in CLI)<br>• Fetches **Parent PID (`PPID`)**, **Memory (MB)**, and **Process Status**<br>• Adds a **Zombie (`Z`) Process Scanner**<br>• Separates **`SIGTERM` (Graceful)** vs. **`SIGKILL` (Force)** |
| **`storage_profiler.py`** | Backend for Tab 2 | • Adds **`inode` check** (`os.stat().st_ino`) to skip hard links<br>• Adds **4 KB partial-hash pre-filter** before full hashing<br>• Adds **`run_benchmark()`** to time `1`, `2`, and `4` worker threads |
| **`app.py`** | Frontend Dashboard | • Streamlit 2-tab web UI (`st.tabs`)<br>• Top KPI metrics (CPU, RAM, Open Ports, Zombies)<br>• Interactive `Kill` buttons, duplicate table, and **Thread Speedup Bar Chart** |
| **`create_demo_data.py`** | Live Demo Helper | • Generates `./demo_folder` with ~50 dummy files (including exact duplicates with different names) so your live demo runs in 3 seconds |

---

## 3. Step-by-Step Build Checklist

### Step 1: Set Up Your Clean Workspace
1. Unzip `twinTrim-main.zip` and `killport-main.zip` into a separate `reference_zips/` folder so you can read their `.py` files.
2. Create a clean project folder named `syspulse-os-guardian/` with only these files:
   ```text
   syspulse-os-guardian/
   ├── app.py
   ├── process_guardian.py
   ├── storage_profiler.py
   ├── create_demo_data.py
   ├── PRD.md
   └── DEV_GUIDE.md


## 3. Step-by-Step Build Checklist

### 1. Set Up Your Clean Workspace
- [ ] Unzip `twinTrim-main.zip` and `killport-main.zip` into a separate `reference_zips/` folder so you can read their `.py` files.
- [ ] Create a clean folder named `syspulse-os-guardian/` containing only `app.py`, `process_guardian.py`, `storage_profiler.py`, `create_demo_data.py`, `PRD.md`, and `DEV_GUIDE.md`.
- [ ] Run `pip install streamlit psutil pandas` in your terminal inside `syspulse-os-guardian/`.

### 2. Build `process_guardian.py`
- [ ] Adapt the `psutil.net_connections()` loop from `killport` to return `Port`, `Protocol`, `PID`, `PPID`, `Name`, `Status`, and `Memory_MB`.
- [ ] Add `get_zombies()` using `psutil.process_iter(['pid', 'ppid', 'name', 'status'])` to catch any process in `psutil.STATUS_ZOMBIE`.
- [ ] Add `kill_process(pid, force=False)` calling `.terminate()` (`SIGTERM`) or `.kill()` (`SIGKILL`).

### 3. Build `storage_profiler.py`
- [ ] Adapt the `ThreadPoolExecutor` + `threading.Lock` pattern from `twinTrim`.
- [ ] Filter files in 3 stages: **Size & Inode Filter** (`st_size`, `(st_dev, st_ino)`), **Partial Hash** (`f.read(4096)`), and **Full Hash** (SHA-256).
- [ ] Wrap the scan inside `benchmark_scan(folder_path)` to run with `max_workers=1`, `2`, and `4` and return execution times.

### 4. Build `create_demo_data.py` & `app.py`
- [ ] Write `create_demo_data.py` to populate `./demo_folder` with ~200 MB of test files (unique files copied 3–4 times each across subfolders).
- [ ] Write `app.py` using Streamlit and launch it with `streamlit run app.py`.