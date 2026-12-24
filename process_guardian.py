"""
SysPulse - Module A: Process & Port Guardian
================================================
Backend for Tab 1 of the dashboard.

Adapted from the `killport` reference project (dannysepler/killport):
  - keeps the psutil port -> PID mapping loop with AccessDenied / ZombieProcess
    exception handling (killport.py, get_processes()).
Added beyond the reference ZIP:
  - lists ALL listening sockets (not just CLI-supplied ports)
  - enriches each socket with PPID, process status, and RAM usage
  - zombie (Z) process scanner with parent identification
  - separates graceful SIGTERM (.terminate()) from forced SIGKILL (.kill())

OS concepts demonstrated: network sockets, file descriptors,
process control block (PCB), process states & hierarchy, kernel signals.
"""

from __future__ import annotations

import psutil

# States of a TCP socket that mean "this port is taken by a live process".
LISTEN_STATES = {"LISTEN"}
# For UDP there is no LISTEN state - an open UDP "socket" is shown as NONE/CONN.
UDP_STATES = {"NONE", "CONN", "IDLE"}


# ---------------------------------------------------------------------------
# FR-1.1 : scan all active TCP/UDP listening sockets -> PID/PPID/name/RAM
# ---------------------------------------------------------------------------
def get_port_table() -> list[dict]:
    """Return one row per (port, protocol, pid) listening socket.

    The per-process .connections() call reads the kernel socket table via
    /proc/<pid>/fd (Linux) - i.e. we walk file descriptors to find sockets,
    exactly the File-Descriptor concept from the PRD.
    """
    rows: dict[tuple, dict] = {}
    for proc in psutil.process_iter(attrs=["pid", "ppid", "name", "status"]):
        try:
            info = proc.info
            # psutil >= 6 renamed connections() -> net_connections()
            getter = getattr(proc, "net_connections", None) or proc.connections
            conns = getter(kind="inet")
        except (psutil.AccessDenied, psutil.ZombieProcess, psutil.NoSuchProcess):
            # FR-1.4 : privileged processes are skipped, never crash the UI
            continue

        for conn in conns:
            if not conn.laddr:
                continue
            proto = "TCP" if conn.family.name == "AF_INET" else "TCP6"
            if conn.type.name == "SOCK_DGRAM":
                proto = proto.replace("TCP", "UDP")
                if conn.status not in UDP_STATES:
                    continue
            elif conn.status not in LISTEN_STATES:
                continue

            try:
                mem_mb = proc.memory_info().rss / (1024 * 1024)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                mem_mb = 0.0

            key = (conn.laddr.port, proto, info["pid"])
            rows[key] = {
                "Port": conn.laddr.port,
                "Protocol": proto,
                "PID": info["pid"],
                "PPID": info["ppid"],
                "Name": info["name"] or "?",
                "State": conn.status,
                "Memory_MB": round(mem_mb, 1),
            }

    return sorted(rows.values(), key=lambda r: (r["Port"], r["PID"]))


# ---------------------------------------------------------------------------
# FR-1.2 : zombie process detector
# ---------------------------------------------------------------------------
def get_zombies() -> list[dict]:
    """Find processes in the Zombie state (terminated but not reaped).

    A zombie has already exited; the kernel keeps only its PCB entry until
    the parent calls wait() - so the parent (PPID) is the one to blame.
    """
    zombies = []
    for proc in psutil.process_iter(attrs=["pid", "ppid", "name", "status"]):
        try:
            if proc.info["status"] != psutil.STATUS_ZOMBIE:
                continue
            parent_name = "?"
            try:
                parent = proc.parent()
                if parent is not None:
                    parent_name = parent.name()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
            zombies.append(
                {
                    "PID": proc.info["pid"],
                    "PPID": proc.info["ppid"],
                    "Name": proc.info["name"] or "?",
                    "Parent": parent_name,
                }
            )
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return zombies


# ---------------------------------------------------------------------------
# FR-1.3 / FR-1.4 : signalling - graceful SIGTERM vs forced SIGKILL
# ---------------------------------------------------------------------------
def kill_process(pid: int, force: bool = False) -> tuple[bool, str]:
    """Send SIGTERM (graceful, lets the process clean up) or SIGKILL (forced).

    Returns (success, message) so the UI can show a toast instead of crashing.
    """
    signal_name = "SIGKILL (Force)" if force else "SIGTERM (Graceful)"
    try:
        proc = psutil.Process(pid)
        name = proc.name()
        if force:
            proc.kill()          # SIGKILL - handled by the kernel, cannot be caught
        else:
            proc.terminate()     # SIGTERM - catchable, process may clean up
        proc.wait(timeout=3)     # reap the child, avoid leaving a zombie behind
        return True, f"{signal_name} sent to {name} (PID {pid}) - terminated."
    except psutil.NoSuchProcess:
        return False, f"PID {pid} no longer exists (already dead)."
    except psutil.AccessDenied:
        return False, f"Access denied: PID {pid} needs elevated privileges."
    except psutil.TimeoutExpired:
        return True, f"{signal_name} sent to PID {pid} - still shutting down."
    except Exception as exc:  # pragma: no cover - defensive
        return False, f"Failed to signal PID {pid}: {exc}"


# ---------------------------------------------------------------------------
# FR-3.1 : top-level telemetry for the KPI cards
# ---------------------------------------------------------------------------
def get_system_stats() -> dict:
    """CPU %, RAM %, listening-port count and zombie count in one call."""
    stats = {
        "cpu": psutil.cpu_percent(interval=0.2),
        "ram": psutil.virtual_memory().percent,
        "ports": 0,
        "zombies": 0,
    }
    try:
        stats["ports"] = len(get_port_table())
    except Exception:
        pass
    try:
        stats["zombies"] = len(get_zombies())
    except Exception:
        pass
    return stats


if __name__ == "__main__":
    # Quick manual test:  python process_guardian.py
    print(f"CPU {get_system_stats()['cpu']}%  |  scanning ports...")
    for row in get_port_table()[:15]:
        print(row)
    zoms = get_zombies()
    print(f"zombies: {len(zoms)}")
