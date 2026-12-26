"""
SysPulse / SysPulse - Intelligent System Monitoring and Threat Detection
===========================================================================
Streamlit dashboard (Module C): dark security-console UI, sidebar nav,
live KPI cards, kill / delete buttons, benchmark chart.

Run:  streamlit run app.py
Nav:  Dashboard · Process Guardian · Storage Profiler
"""

from __future__ import annotations

import datetime as _dt
import os
import sys
import time

import pandas as pd
import psutil
import streamlit as st
import streamlit.components.v1 as components

import process_guardian as pg
import storage_profiler as sp

LOGO_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "assets", "logo.png")

st.set_page_config(page_title="SysPulse — System Monitor",
                   page_icon=LOGO_PATH if os.path.isfile(LOGO_PATH) else "🛡️",
                   layout="wide")

# ===========================================================================
# THEME: dark security-console skin (navy + electric blue + alert red)
# ===========================================================================
# Two palettes, switched by CSS variables. The active one is chosen by reading
# the colours Streamlit is actually showing (Light / Dark / System all work).
ACCENT = "#3b82f6"
BG, PANEL, CARD, BORDER = "var(--sp-bg)", "var(--sp-panel)", "var(--sp-card)", "var(--sp-border)"
TEXT, MUTED, RED, GREEN = "var(--sp-text)", "var(--sp-muted)", "var(--sp-red)", "var(--sp-green)"

_LIGHT = """--sp-bg:#ffffff; --sp-panel:#e8f0fb; --sp-card:#eef4fc; --sp-border:#d3e0f2;
  --sp-text:#0f172a; --sp-muted:#5b6b82; --sp-red:#dc2626; --sp-green:#16a34a;"""
_DARK = """--sp-bg:#0b1220; --sp-panel:#111a2c; --sp-card:#131f36; --sp-border:#1f2d47;
  --sp-text:#e6edf7; --sp-muted:#8fa1bd; --sp-red:#ef4444; --sp-green:#22c55e;"""

st.markdown(
    f"""<style>
      :root {{ {_LIGHT} }}
      @media (prefers-color-scheme: dark) {{ :root:not([data-sp]) {{ {_DARK} }} }}
      :root[data-sp="dark"] {{ {_DARK} }}
      :root[data-sp="light"] {{ {_LIGHT} }}
    </style>""",
    unsafe_allow_html=True,
)
components.html(
    """<script>
    const p = window.parent, d = p.document;
    function sync() {
      const fg = p.getComputedStyle(d.querySelector('.stApp')).color;
      const m = fg.match(/[0-9]+/g);
      if (!m) return;
      const lum = (0.299 * m[0] + 0.587 * m[1] + 0.114 * m[2]);
      d.documentElement.setAttribute('data-sp', lum > 128 ? 'dark' : 'light');
    }
    sync();
    if (!p.__spTimer) p.__spTimer = p.setInterval(sync, 400);
    </script>""",
    height=0,
)

st.markdown(
    f"""
    <style>
      /* ---------- app background & text ---------- */
      .stApp {{ background: {BG}; }}
      [data-testid="stHeader"] {{ background: {BG}; }}
      /* logo art has a black backdrop: keep it as a rounded dark tile */
      [data-testid="stSidebar"] [data-testid="stImage"] img {{
          border-radius: 16px;
      }}
      .stButton > button[kind="primary"] {{
          background: {ACCENT}; border-color: {ACCENT}; color: #fff !important;
      }}
      [data-testid="stHeader"] * {{ color: {MUTED} !important; }}
      [data-testid="stToolbar"] svg {{ fill: {MUTED}; }}
      h1, h2, h3, h4 {{ color: {TEXT} !important; font-weight: 700; }}
      p, span, li, label {{ color: {MUTED} !important; }}
      [data-testid="stMarkdownContainer"] strong {{ color: {TEXT} !important; }}

      /* ---------- sidebar ---------- */
      [data-testid="stSidebar"] {{
          background: {PANEL};
          border-right: 1px solid {BORDER};
      }}
      [data-testid="stSidebar"] * {{ color: {TEXT} !important; }}
      [data-testid="stSidebar"] [data-testid="stRadio"] label {{
          background: transparent; border-radius: 10px; padding: 6px 10px;
          transition: background .15s;
      }}
      [data-testid="stSidebar"] [data-testid="stRadio"] label:hover {{
          background: {CARD};
      }}

      /* ---------- metric KPI cards ---------- */
      [data-testid="stMetric"] {{
          background: {CARD};
          border: 1px solid {BORDER};
          border-radius: 14px;
          padding: 16px 18px;
      }}
      [data-testid="stMetricLabel"] p {{ color: {MUTED} !important; }}
      [data-testid="stMetricValue"] {{ color: {TEXT} !important; }}

      /* ---------- dataframes ---------- */
      [data-testid="stDataFrame"] {{
          border: 1px solid {BORDER}; border-radius: 14px; overflow: hidden;
      }}

      /* ---------- buttons ---------- */
      .stButton > button {{
          border-radius: 10px; border: 1px solid {BORDER};
          background: {CARD}; color: {TEXT} !important; font-weight: 600;
      }}
      .stButton > button:hover {{
          border-color: {ACCENT}; color: {ACCENT} !important;
      }}
      /* the dangerous action button (marked via .kill-btn wrapper) */
      .kill-btn button {{
          background: rgba(239,68,68,.12) !important;
          border: 1px solid {RED} !important; color: {RED} !important;
      }}
      .kill-btn button:hover {{
          background: {RED} !important; color: #fff !important;
      }}
      .kill-btn button:disabled {{
          opacity: .45;
      }}

      /* ---------- alerts / code ---------- */
      code, pre {{ background: {PANEL} !important; color: {TEXT} !important;
          border-radius: 10px; border: 1px solid {BORDER}; }}

      /* ---------- top bar pills ---------- */
      .pulse-topbar {{
          display: flex; align-items: center; gap: 18px;
          padding: 6px 4px 0 4px;
      }}
      .pulse-pill {{
          display: inline-flex; align-items: center; gap: 8px;
          background: rgba(34,197,94,.12); border: 1px solid rgba(34,197,94,.4);
          color: {GREEN} !important; padding: 5px 14px; border-radius: 999px;
          font-size: 13px; font-weight: 600;
      }}
      .pulse-pill.alert {{
          background: rgba(239,68,68,.12); border-color: rgba(239,68,68,.5);
          color: {RED} !important;
      }}
      .pulse-pill .dot {{
          width: 8px; height: 8px; border-radius: 50%;
          background: currentColor; box-shadow: 0 0 8px currentColor;
      }}
      .pulse-clock {{ color: {MUTED} !important; font-size: 13px; }}

      /* ---------- footer status bar ---------- */
      .pulse-footer {{
          background: {PANEL}; border-top: 1px solid {BORDER};
          padding: 8px 22px; font-size: 12px; color: {MUTED} !important;
          display: flex; gap: 20px; align-items: center;
          margin: 24px -8.5rem -3rem -8.5rem;   /* bleed across block gutters */
      }}
      .pulse-footer .ok {{ color: {GREEN} !important; font-weight: 600; }}
      .block-container {{ padding-bottom: 2rem; }}
    </style>
    """,
    unsafe_allow_html=True,
)

# ------------------------- session state (button callbacks) ---------------
ss = st.session_state
ss.setdefault("last_action", "")
ss.setdefault("scan_result", None)
ss.setdefault("benchmark", None)
ss.setdefault("cpu_hist", [])

# ===========================================================================
# SIDEBAR — branding & navigation
# ===========================================================================
with st.sidebar:
    if os.path.isfile(LOGO_PATH):
        st.image(LOGO_PATH, use_container_width=True)
        logo_html = ""
    else:
        logo_html = '<div style="font-size:52px; line-height:1;">🛡️</div>'
    st.markdown(
        f"""
        <div style="text-align:center; padding: 6px 0 6px 0;">
          {logo_html}
          <div style="font-size:26px; font-weight:800; color:{TEXT};">SysPulse</div>
          <div style="font-size:12px; color:{MUTED};">Monitor • Protect • Optimize</div>
        </div>
        <hr style="border:none; border-top:1px solid {BORDER}; margin: 14px 0;">
        """,
        unsafe_allow_html=True,
    )
    page = st.radio("Navigation",
                    ["🏠 Dashboard", "🛡️ Process Guardian", "💾 Storage Profiler"],
                    label_visibility="collapsed")
    st.markdown(
        f"""
        <hr style="border:none; border-top:1px solid {BORDER}; margin: 14px 0;">
        <div style="padding: 10px 4px;">
          <div style="font-size:13px; font-weight:700; color:{GREEN};">
            ● System Online</div>
          <div style="font-size:11px; color:{MUTED};">All systems operational</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# ===========================================================================
# TOP BAR — status pill + last updated + refresh
# ===========================================================================
stats = pg.get_system_stats()
ss.cpu_hist = (ss.cpu_hist + [stats["cpu"]])[-30:]  # rolling CPU history
alert = stats["zombies"] > 0

top1, top2, top3 = st.columns([3, 1.2, 0.8])
with top1:
    st.markdown(
        f"""
        <div class="pulse-topbar">
          <span class="pulse-pill {'alert' if alert else ''}"><span class="dot"></span>
            {"Zombies Detected" if alert else "System Active"}</span>
          <span class="pulse-clock">🕐 Last Updated:
            {_dt.datetime.now().strftime("%I:%M %p")}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
with top2:
    st.markdown(
        f"""
        <div class="pulse-topbar" style="justify-content:center;">
          <span class="pulse-clock">✉️ {len(psutil.pids())} processes</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
with top3:
    if st.button("🔄 Refresh", use_container_width=True):
        st.rerun()

# ===========================================================================
# KPI CARDS (FR-3.1) — with CPU sparkline
# ===========================================================================
def _sparkline(values: list[float], color: str, w: int = 170, h: int = 34) -> str:
    if len(values) < 2:
        return ""
    lo, hi = min(values), max(values)
    rng = (hi - lo) or 1.0
    pts = [f"{i / (len(values) - 1) * w:.0f},"
           f"{h - (v - lo) / rng * (h - 6) - 3:.1f}" for i, v in enumerate(values)]
    return (f'<svg width="{w}" height="{h}" style="opacity:.85;">'
            f'<polyline points="{" ".join(pts)}" fill="none" stroke="{color}" '
            f'stroke-width="2" stroke-linejoin="round"/></svg>')


c1, c2, c3, c4 = st.columns(4)
c1.metric("🖥️ CPU Usage", f"{stats['cpu']:.1f} %",
          delta="▲ rising" if len(ss.cpu_hist) > 1 and stats["cpu"] > ss.cpu_hist[-2] else None,
          delta_color="inverse")
c2.metric("🧠 RAM Usage", f"{stats['ram']:.1f} %")
c3.metric("🔌 Active Listening Ports", stats["ports"])
c4.metric("☣️ Zombie Processes", stats["zombies"],
          delta="⚠️ action needed" if alert else "✅ all reaped",
          delta_color="inverse" if alert else "normal")

# CPU sparkline tucked under the CPU card (matches the mockup's curve)
st.markdown(
    f"""<div style="margin-top:-58px; margin-bottom:10px; padding-left:2px;">
          {_sparkline(ss.cpu_hist, ACCENT)}</div>""",
    unsafe_allow_html=True,
)

# ===========================================================================
# ROUTING — sidebar pages
# ===========================================================================
show_guardian = page in ("🏠 Dashboard", "🛡️ Process Guardian")
show_storage = page in ("🏠 Dashboard", "💾 Storage Profiler")

if page == "🏠 Dashboard":
    st.subheader("📊 System Overview")
    d1, d2, d3 = st.columns(3)
    d1.metric("Total Processes", len(psutil.pids()))
    d1.metric("Boot Time", _dt.datetime.fromtimestamp(psutil.boot_time())
              .strftime("%d %b %Y, %H:%M"))
    d2.metric("CPU Cores (phys / logical)",
              f"{psutil.cpu_count(logical=False)} / {psutil.cpu_count()}")
    d2.metric("Swap Used", f"{psutil.swap_memory().percent:.1f} %")
    root = "C:\\" if os.name == "nt" else "/"
    d3.metric("Disk Used (root)", f"{psutil.disk_usage(root).percent:.1f} %")
    d3.metric("SysPulse Version", "1.0")

# ===========================================================================
# TAB 1 - Process & Port Guardian (backend: process_guardian.py)
# ===========================================================================
if show_guardian:
    st.markdown("### 🛡️ Port & Process Guardian")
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
                (st.success if ok else st.error)(msg)
                time.sleep(0.5)
                st.rerun()
    with col2:
        st.markdown('<div class="kill-btn">', unsafe_allow_html=True)
        confirm = st.checkbox("I understand SIGKILL cannot be caught")
        clicked = st.button("🔴 Force Kill (SIGKILL)", disabled=not confirm,
                            use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)
        if clicked and target_pid and confirm:
            ok, msg = pg.kill_process(target_pid, force=True)
            (st.success if ok else st.error)(msg)
            time.sleep(0.5)
            st.rerun()

    # ---- FR-1.2 : zombie detector ----
    st.markdown("#### ☣️ Zombie Process Detector")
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
    st.code('# In a terminal — parent never calls wait(), child exits -> zombie:\n'
            'python3 -c "import os, time\n'
            '   pid = os.fork()\n'
            '   if pid > 0: time.sleep(300)\n'
            '   else: os._exit(0)"',
            language="python")

# ===========================================================================
# TAB 2 - Storage Profiler (backend: storage_profiler.py)
# ===========================================================================
if show_storage:
    st.markdown("### 💾 Multi-Threaded Storage Profiler")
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
                           f"freed {freed / 1024:.0f} KB. "
                           "Resource reclamation done.")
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

# ===========================================================================
# FOOTER STATUS BAR
# ===========================================================================
st.markdown(
    f"""
    <div class="pulse-footer">
      <span class="ok">● System Online</span>
      <span>All systems operational</span>
      <span style="margin-left:auto;">SysPulse v1.0 · Python
        {sys.version_info.major}.{sys.version_info.minor} ·
        psutil {psutil.__version__}</span>
    </div>
    """,
    unsafe_allow_html=True,
)
