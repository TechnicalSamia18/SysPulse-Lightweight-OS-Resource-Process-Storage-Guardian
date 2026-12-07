# Product Requirements Document (PRD)
**Project Name:** SysPulse — OS Process, Port & Multi-Threaded Storage Guardian  
**Course:** Operating Systems (5th Semester)  
**Target Platform:** Cross-Platform Desktop/Web Utility (Windows / Linux / macOS)  
**Tech Stack:** Python 3.10+, Streamlit, `psutil`, `concurrent.futures`, `threading`, `hashlib`, `pandas`

---

## 1. Problem Statement
1. **Orphaned Processes & Blocked Ports:** During software development, crashed servers frequently leave background processes holding network ports (e.g., `3000`, `8000`, `8080`) or entering zombie (`Z`) states, forcing users to manually hunt down Process IDs (`PID`s) via command-line tools.
2. **Slow, Single-Threaded Duplicate File Scans:** Default OS file explorers scan directories sequentially and rely on filenames rather than content hashes, resulting in high I/O latency and wasted disk space across `Downloads` and project directories.

## 2. Project Objectives
Build a unified, user-space Operating System utility with an interactive web dashboard that demonstrates core OS mechanisms in real time:
- **Process & Socket Management:** Inspect active network ports, map them to `PID` and Parent PID (`PPID`), detect zombie processes, and send graceful (`SIGTERM`) or forced (`SIGKILL`) signals.
- **Concurrency & Synchronization:** Accelerate duplicate file detection using a producer-consumer thread pool (`ThreadPoolExecutor`) protected by mutex locks (`threading.Lock`).
- **Filesystem & I/O Optimization:** Reduce disk read overhead using `inode` hard-link filtering (`os.stat`) and two-stage partial hashing (`4 KB` header check before full file hashing).
- **Live Performance Benchmarking:** Visually compare single-threaded vs. multi-threaded (`1, 2, 4` workers) execution speed during the live presentation.

## 3. Core Functional Requirements

### Module A: Process & Port Guardian (`process_guardian.py`)
| ID | Requirement | OS Concept Demonstrated |
| :--- | :--- | :--- |
| **FR-1.1** | Scan all active TCP/UDP listening sockets and map them to owning `PID`, `PPID`, process name, and RAM usage. | Network Sockets, File Descriptors, Process Control Block (PCB) |
| **FR-1.2** | Scan the process table to detect and highlight Zombie processes (`status == Z`) along with their parent `PPID`. | Process States (`Running`, `Sleeping`, `Zombie`) & Process Hierarchy |
| **FR-1.3** | Allow users to terminate a selected process using either **Graceful Stop (`SIGTERM`)** or **Force Kill (`SIGKILL`)**. | Inter-Process Signaling & Kernel Signal Handling |
| **FR-1.4** | Handle `AccessDenied` and `NoSuchProcess` exceptions gracefully without crashing the dashboard. | Kernel Privilege Rings & Error Handling |

### Module B: Multi-Threaded Storage Profiler (`storage_profiler.py`)
| ID | Requirement | OS Concept Demonstrated |
| :--- | :--- | :--- |
| **FR-2.1** | Group files by byte size first and skip files sharing identical `(st_dev, st_ino)` identifiers. | Filesystem Metadata (`stat` / `inode` table) |
| **FR-2.2** | Perform two-stage hashing: hash the first `4096` bytes (`4 KB`) before reading the full file. | Buffered File I/O & Latency Reduction |
| **FR-2.3** | Execute file hashing across configurable worker threads (`1, 2, 4`) using a mutex lock for shared dictionary writes. | Multithreading, Thread Pools & Mutex Synchronization |
| **FR-2.4** | Run a built-in benchmark comparing `1` vs. `2` vs. `4` threads and allow safe deletion of duplicate files. | Parallel Speedup & Resource Reclamation |

### Module C: Interactive Dashboard (`app.py`)
| ID | Requirement | Description |
| :--- | :--- | :--- |
| **FR-3.1** | Display real-time top-level OS telemetry cards (CPU %, RAM %, Active Ports, Zombie Count). | Live Kernel Telemetry |
| **FR-3.2** | Provide a clean 2-tab interface separating **Port & Process Guardian** and **Storage Profiler**. | User-Space Presentation Layer |
| **FR-3.3** | Render an interactive bar chart comparing thread-count execution times (`1` vs. `2` vs. `4` threads). | Visual Benchmark Proof |

## 4. Non-Functional Requirements
- **Demo Reliability:** Must complete a benchmark scan on a 50-file test dataset (`./demo_folder`) in under 5 seconds.
- **Safety:** Must never delete hard-linked system files or terminate critical OS kernel processes without user confirmation.