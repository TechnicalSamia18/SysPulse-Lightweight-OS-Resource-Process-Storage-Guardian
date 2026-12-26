# Product Requirements Document (PRD)
**Project Name:** SysPulse: OS Process, Port & Multi-Threaded Storage Guardian  
**Course:** Operating Systems (5th Semester), Batch CS 24 B  
**Instructor:** Kiran Jabeen  
**Platform:** Runs on Windows, Linux and macOS (tested on Windows 11)  
**Tech Stack:** Python 3.10+, Streamlit (>= 1.46), `psutil`, `pandas`, `concurrent.futures`, `threading`, `hashlib`  
**Links:** [GitHub](https://github.com/TechnicalSamia18/SysPulse-Lightweight-OS-Resource-Process-Storage-Guardian) | [Live app](https://syspulse.streamlit.app/)

---

## 1. Problem Statement
1. **Blocked ports and leftover processes:** A crashed development server can keep a network port (for example `3000`, `8000`, `8080`) occupied, or leave zombie (`Z`) processes. Users then have to find the Process ID (PID) with command-line tools.
2. **Slow duplicate-file search:** Comparing files one by one is slow, and comparing names is not reliable. Duplicate files waste disk space in folders such as `Downloads`.

## 2. Project Objectives
Build a user-space utility with a web dashboard that shows these OS ideas with real data:
- **Process and socket management:** list open ports, map each to its `PID` and parent PID (`PPID`), detect zombie processes, and send graceful (`SIGTERM`) or forced (`SIGKILL`) termination.
- **Concurrency and synchronisation:** find duplicate files with a thread pool (`ThreadPoolExecutor`) whose shared results are protected by a mutex (`threading.Lock`).
- **File system and I/O:** skip hard links using `(st_dev, st_ino)` from `os.stat`, and read only the first 4 KB of a file before deciding whether to read all of it.
- **Benchmarking:** compare the scan time with 1, 2 and 4 worker threads.

## 3. Functional Requirements

### Module A: Process and Port Guardian (`process_guardian.py`)
| ID | Requirement | OS Concept |
| :--- | :--- | :--- |
| **FR-1.1** | List all listening TCP/UDP sockets with port, protocol, `PID`, `PPID`, process name, status and RAM usage. | Sockets, file descriptors, process control block |
| **FR-1.2** | Scan the process table for zombie processes (`status == zombie`) and show their parent `PPID`. | Process states and hierarchy |
| **FR-1.3** | Terminate a process by PID with **Graceful Stop (`SIGTERM`)** or **Force Kill (`SIGKILL`)**. Force Kill needs a confirmation tick-box. | Signals |
| **FR-1.4** | Handle `AccessDenied`, `NoSuchProcess` and timeout errors and show a message instead of crashing. | Privilege and error handling |

### Module B: Multi-Threaded Storage Profiler (`storage_profiler.py`)
| ID | Requirement | OS Concept |
| :--- | :--- | :--- |
| **FR-2.1** | Group files by size and skip files that share the same `(st_dev, st_ino)` (hard links). Empty files are ignored. | File metadata, inodes |
| **FR-2.2** | Two-stage hashing: SHA-256 of the first `4096` bytes, then SHA-256 of the whole file only for files whose first 4 KB matched. | Buffered file I/O |
| **FR-2.3** | Hash files on 1, 2 or 4 worker threads; writes to the shared dictionaries are protected by a `threading.Lock`. | Threads, thread pools, mutex |
| **FR-2.4** | Run a benchmark with 1, 2 and 4 threads, and delete duplicate copies (one original is always kept) after confirmation. | Speed-up, reclaiming space |

### Module C: Dashboard (`app.py`)
| ID | Requirement |
| :--- | :--- |
| **FR-3.1** | Show live KPI cards: CPU %, RAM %, open ports, zombie count. |
| **FR-3.2** | Sidebar navigation with three pages: **Dashboard** (overview of both tools), **Process Guardian**, **Storage Profiler**. |
| **FR-3.3** | Show a bar chart of scan time for 1, 2 and 4 threads, with the speed-up of each. |
| **FR-3.4** | Support a light theme (white page, light-blue sidebar and cards) and a dark theme (navy), following the Streamlit theme menu. |

## 4. Non-Functional Requirements
- **Safety:** Hard-linked files are never treated as duplicates. One original of every duplicate set is kept. Deleting files and force-killing a process need an explicit confirmation.
- **Reliability:** The app must not crash when a process disappears or access is denied.
- **Portability:** Only Python packages from `requirements.txt` are needed. Features that exist only on Linux/macOS (zombie processes, real signals) simply show nothing or behave like `kill` on Windows.
- **Demo data:** `create_demo_data.py` creates `demo_folder` with 76 files (about 91.7 MB) in 20 duplicate sets (46 extra copies) and 10 unique files. A fixed random seed makes the data the same every time.

## 5. Out of Scope / Known Limits
- The hosted app on Streamlit Community Cloud inspects the cloud server, not the user's computer. Scanning local folders needs a local run.
- Deleted duplicates are removed permanently (no Recycle Bin).
- On Windows there are no zombie processes, and `terminate()` and `kill()` both end the process immediately.
