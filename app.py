"""
SentinelOS - Intelligent System Monitoring and Threat Detection
================================================================
Streamlit dashboard (Module C): 2-tab UI + live KPI cards + charts +
kill / delete buttons.

Run:  streamlit run app.py
Tabs: (1) Port & Process Guardian   (2) Storage Profiler
"""

from __future__ import annotations

import os
import time

import pandas as pd
import psutil
import streamlit as st

import process_guardian as pg
import storage_profiler as sp

st.set_page_config(page_title="SentinelOS", page_icon="🛡️", layout="wide")

# ------------------------- session state (button callbacks) ---------------
ss = st.session_state
ss.setdefault("last_action", "")
ss.setdefault("scan_result", None)
ss.setdefault("benchmark", None)

# ================================ HEADER ==================================
st.title("🛡️ SentinelOS")
st.caption("Intelligent System Monitoring and Threat Detection — "
           "OS Process, Port & Multi-Threaded Storage Guardian")

# ------------------------- FR-3.1 live KPI cards ---------------------------
stats = pg.get_system_stats()
c1, c2, c3, c4 = st.columns(4)
c1.metric("CPU Usage", f"{stats['cpu']:.1f} %")
c2.metric("RAM Usage", f"{stats['ram']:.1f} %")
c3.metric("Active Listening Ports", stats["ports"])
c4.metric("🧟 Zombie Processes", stats["zombies"],
          delta="danger" if stats["zombies"] else "clear",
          delta_color="inverse" if stats["zombies"] else "normal")

if st.button("🔄 Refresh telemetry"):
    st.rerun()

tab1, tab2 = st.tabs(["🔌 Port & Process Guardian", "💾 Storage Profiler"])

# ===========================================================================
# TAB 1 - Process & Port Guardian (backend: process_guardian.py)
# ===========================================================================
with tab1:
    st.subheader("Listening Sockets → Owning Process")
    st.caption("Every row is a port the kernel has open for a live process — "
               "mapped through file descriptors to its PID, parent PID (PPID) "
               "and RAM footprint.")

    with st.spinner("Scanning the process table…"):
        port_rows = pg.get_port_table()
    df = pd.DataFrame(port_rows)
    st.dataframe(df, use_container_width=True, height=320, hide_index=True)

    # ---- FR-1.3 : kill a process by PID (SIGTERM vs SIGKILL) ----
    st.markdown("#### ⚡ Terminate a Process")
    col_a, col_b, col_c = st.columns([1, 1, 2])
    with col_a:
        port_pids = sorted({r["PID"] for r in port_rows})
        pid_choice = st.selectbox("PID (from the table above)",
                                  port_pids if port_pids else [0])
    with col_b:
        any_pid = st.text_input("…or type any PID manually", "")
    target_pid = None
    if any_pid.strip().isdigit():
        target_pid = int(any_pid.strip())
    elif pid_choice:
        target_pid = int(pid_choice)

    col1, col2 = st.columns(2)
    with col1:
        if st.button("🟠 Graceful Stop (SIGTERM)", use_container_width=True):
            if target_pid:
                ok, msg = pg.kill_process(target_pid, force=False)
                ss.last_action = msg
                (st.success if ok else st.error)(msg)
                time.sleep(0.5)
                st.rerun()
    with col2:
        confirm = st.checkbox("I understand SIGKILL cannot be caught by the process")
        if st.button("🔴 Force Kill (SIGKILL)", disabled=not confirm,
                     use_container_width=True):
            if target_pid and confirm:
                ok, msg = pg.kill_process(target_pid, force=True)
                ss.last_action = msg
                (st.success if ok else st.error)(msg)
                time.sleep(0.5)
                st.rerun()

    # ---- FR-1.2 : zombie detector ----
    st.markdown("#### 🧟 Zombie Process Detector")
    zombies = pg.get_zombies()
    if zombies:
        st.error(f"{len(zombies)} zombie process(es) found — their parent must "
                 "wait() to reap them.")
        st.dataframe(pd.DataFrame(zombies), use_container_width=True,
                     hide_index=True)
        zombie_parents = sorted({z["PPID"] for z in zombies})
        zpick = st.selectbox("Reap by terminating the parent PPID",
                             zombie_parents)
        if st.button("Terminate parent process"):
            ok, msg = pg.kill_process(zpick, force=False)
            (st.success if ok else st.error)(msg)
            time.sleep(0.5)
            st.rerun()
    else:
        st.success("No zombie processes — every terminated child has been "
                   "reaped by its parent. ✅")

    st.markdown("#### 💡 Demo: create a zombie in 5 seconds")
    st.code("python -c \"import os,time;\"\n"
            "# In a terminal:\n"
            "# python3 -c \"import os, time, sys\n"
            "#   pid = os.fork()\n"
            "#   if pid > 0: time.sleep(300)   # parent sleeps, never waits\n"
            "#   else: os._exit(0)             # child exits -> zombie\"",
            language="python")

# ===========================================================================
# TAB 2 - Storage Profiler (backend: storage_profiler.py)
# ===========================================================================
with tab2:
    st.subheader("Multi-Threaded Duplicate File Finder")
    st.caption("3-stage pipeline: size + inode filter → 4 KB partial hash → "
               "full SHA-256. Hashing runs on a ThreadPoolExecutor whose "
               "shared result dictionaries are protected by a mutex lock.")

    colL, colR = st.columns([2, 1])
    with colL:
        folder = st.text_input("Folder to scan", os.path.abspath("./demo_folder"))
    with colR:
        workers = st.selectbox("Worker threads", [1, 2, 4], index=2)

    colB1, colB2, colB3 = st.columns([1, 1, 2])
    with colB1:
        run_scan = st.button("🔍 Scan for Duplicates", use_container_width=True,
                             type="primary")
    with colB2:
        run_bench = st.button("⏱️ Benchmark 1 vs 2 vs 4 Threads",
                              use_container_width=True)

    # ---------------- FR-2.1..2.3 : the scan ----------------
    if run_scan:
        if not os.path.isdir(folder):
            st.error(f"'{folder}' is not a folder. Run create_demo_data.py first.")
        else:
            with st.spinner(f"Scanning with {workers} worker thread(s)…"):
                result = sp.scan_folder(folder, max_workers=workers)
            ss.scan_result = result

    res = ss.scan_result
    if res:
        dupes: dict[str, list[str]] = res["duplicates"]
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Files seen", res["files_seen"])
        m2.metric("Same-size groups", res["size_groups"])
        m3.metric("Duplicate sets", len(dupes))
        m4.metric("Scan time", f"{res['elapsed']:.3f} s",
                  f"{res['workers']} threads")

        if dupes:
            st.markdown("#### 📋 Duplicate Groups")
            rows = []
            for h, paths in dupes.items():
                for i, p in enumerate(paths):
                    rows.append({
                        "Group": h[:12] + "…",
                        "Path": p,
                        "Role": "🟢 keep (original)" if i == 0
                                else f"🔴 duplicate ({i})",
                        "Size_KB": round(os.path.getsize(p) / 1024, 1),
                    })
            st.dataframe(pd.DataFrame(rows), use_container_width=True,
                         height=280, hide_index=True)

            # ---- FR-2.4 : safe deletion ----
            waste = sum(os.path.getsize(p) for paths in dupes.values()
                        for p in paths[1:])
            st.warning(f"⚠️ {len(dupes)} duplicate sets — reclaiming the extra "
                       f"copies frees {waste / 1024:.0f} KB.")
            sure = st.checkbox("Confirm deletion of every duplicate copy "
                               "(originals are always kept)")
            if st.button("🗑️ Delete Duplicate Copies", disabled=not sure):
                outcomes = sp.delete_duplicates(dupes)
                freed = sum(o["freed_bytes"] for o in outcomes)
                st.success(f"Deleted {len(outcomes)} files, "
                           f"freed {freed / 1024:.0f} KB. Resource reclamation done.")
                ss.scan_result = None
        else:
            st.info("No duplicates found in this folder. 🎉")

    # ---------------- FR-3.3 : benchmark bar chart ----------------
    if run_bench:
        if not os.path.isdir(folder):
            st.error(f"'{folder}' is not a folder. Run create_demo_data.py first.")
        else:
            with st.spinner("Timing scans with 1, 2 and 4 worker threads…"):
                ss.benchmark = sp.run_benchmark(folder)

    bench = ss.benchmark
    if bench:
        st.markdown("#### 📊 Thread Speedup — Parallel Execution Proof")
        bdf = pd.DataFrame(
            {"Threads": [f"{n} thread(s)" for n in bench],
             "Seconds": [round(t, 3) for t in bench.values()]}
        ).set_index("Threads")
        st.bar_chart(bdf)
        base = bench.get(1) or list(bench.values())[0]
        for n, t in bench.items():
            st.caption(f"{n} worker(s): {t:.3f} s — speedup ×{base / t:.2f} "
                       f"vs single thread")
        st.caption("Reading: adding threads cuts wall-clock time because the "
                   "GIL is released during file I/O (blocking syscalls), so "
                   "multiple read() calls overlap while waiting on the disk.")

st.markdown("---")
st.caption("SentinelOS · built with Python 3.10+, Streamlit, psutil, "
           "concurrent.futures, threading, hashlib, pandas")
