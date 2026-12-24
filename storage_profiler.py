"""
SysPulse - Module B: Multi-Threaded Storage Profiler
=======================================================
Backend for Tab 2 of the dashboard.

Adapted from the `twinTrim` reference project (Kota-Karthik/twinTrim):
  - keeps the ThreadPoolExecutor + as_completed worker pattern
  - keeps the module-level shared store guarded by threading.Lock()
    (twinTrim/dataStructures/allFileMetadata.py, store_lock)
  - keeps chunked hashing but upgrades MD5 -> SHA-256
Added beyond the reference ZIP:
  - FR-2.1  size pre-grouping + (st_dev, st_ino) hard-link skip (inode table)
  - FR-2.2  two-stage hashing: 4 KB partial hash before full-file hash
  - FR-2.3  configurable worker count (1 / 2 / 4) with mutex-protected writes
  - FR-2.4  run_benchmark() timing 1 vs 2 vs 4 threads + safe duplicate deletion

OS concepts demonstrated: inode metadata, buffered file I/O,
thread pools, producer-consumer pattern, mutex synchronisation, speedup.
"""

from __future__ import annotations

import hashlib
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

# 4 KB - matches the filesystem page size used by the kernel's buffer cache.
PARTIAL_HASH_SIZE = 4096
# 128 KB read buffer for the full-hash stage (same idea as twinTrim BUF_SIZE).
BUF_SIZE = 131072


# ---------------------------------------------------------------------------
# Stage 0 helpers: filesystem walk + inode / size filter
# ---------------------------------------------------------------------------
def _collect_candidates(folder: str) -> dict[int, list[dict]]:
    """Walk `folder` once and group file paths by byte size.

    Files with identical (st_dev, st_ino) are hard links to the SAME inode -
    they can never be independent duplicates, so we keep only the first path.
    Two files of different size can never be identical, so size grouping
    lets every later stage work on tiny buckets instead of the whole tree.
    """
    groups: dict[int, list[dict]] = {}
    seen_inodes: set[tuple[int, int]] = set()
    for root, _dirs, files in os.walk(folder):
        for fname in files:
            path = os.path.join(root, fname)
            try:
                st = os.stat(path)  # stat() = kernel inode lookup, no I/O read
            except (OSError, FileNotFoundError):
                continue  # file vanished mid-scan or permission denied
            inode_key = (st.st_dev, st.st_ino)
            if inode_key in seen_inodes:
                continue  # FR-2.1 : skip hard-linked duplicates of one inode
            seen_inodes.add(inode_key)
            if st.st_size == 0:
                continue  # empty files match everything; not useful demo data
            groups.setdefault(st.st_size, []).append(
                {"path": path, "size": st.st_size}
            )
    return groups


# ---------------------------------------------------------------------------
# Stage 1 + Stage 2 hashing (executed inside worker threads)
# ---------------------------------------------------------------------------
def _partial_hash(path: str) -> str | None:
    """Hash only the first 4096 bytes. Cheap pre-filter: a single 4 KB read
    usually comes straight from the page cache instead of hitting the disk."""
    try:
        with open(path, "rb") as fh:
            head = fh.read(PARTIAL_HASH_SIZE)
        return hashlib.sha256(head).hexdigest()
    except (OSError, FileNotFoundError):
        return None


def _full_hash(path: str) -> str | None:
    """SHA-256 over the whole file, streamed in 128 KB buffered chunks."""
    sha = hashlib.sha256()
    try:
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(BUF_SIZE), b""):
                sha.update(chunk)
        return sha.hexdigest()
    except (OSError, FileNotFoundError):
        return None


# ---------------------------------------------------------------------------
# FR-2.3 : the thread-pooled scan with a mutex around shared state
# ---------------------------------------------------------------------------
class DuplicateScanner:
    """Producer-consumer scan: the main thread feeds file buckets to a
    ThreadPoolExecutor; worker results are merged into shared dictionaries
    protected by threading.Lock (a mutex) - mirroring twinTrim's store_lock."""

    def __init__(self, max_workers: int = 4):
        self.max_workers = max(1, int(max_workers))
        self.lock = threading.Lock()          # mutex guarding the dicts below
        self.partial_map: dict[str, list[str]] = {}
        self.full_map: dict[str, list[str]] = {}
        self.files_hashed = 0
        self.bytes_hashed = 0

    # runs inside a worker thread -------------------------------------------
    def _worker(self, bucket: list[dict]) -> None:
        for item in bucket:
            digest = _partial_hash(item["path"])
            if digest is None:
                continue
            with self.lock:                    # FR-2.3 mutex on shared writes
                self.partial_map.setdefault(digest, []).append(item["path"])
                self.files_hashed += 1

    # main-thread driver -----------------------------------------------------
    def scan(self, folder: str) -> dict:
        """Run the 3-stage pipeline and return duplicates + scan statistics."""
        t0 = time.perf_counter()

        groups = _collect_candidates(folder)
        # Only size-groups with 2+ members can hold duplicates.
        buckets = [g for g in groups.values() if len(g) > 1]

        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            futures = [pool.submit(self._worker, b) for b in buckets]
            for fut in as_completed(futures):
                fut.result()  # propagate worker exceptions to the caller

        # Stage 2: full hash only for files that survived the 4 KB pre-filter
        # (same partial digest AND bucket size > 1). This is where the I/O
        # savings come from: identical-looking files are rare.
        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            futures = {}
            for paths in self.partial_map.values():
                if len(paths) > 1:
                    for p in paths:
                        futures[pool.submit(_full_hash, p)] = p
            for fut in as_completed(futures):
                digest = fut.result()
                if digest is None:
                    continue
                with self.lock:
                    self.full_map.setdefault(digest, []).append(futures[fut])
                    self.files_hashed += 1

        elapsed = time.perf_counter() - t0
        # sort so the "original" kept by delete_duplicates() is deterministic
        # (as_completed order is not)
        duplicates = {h: sorted(p) for h, p in self.full_map.items() if len(p) > 1}
        return {
            "duplicates": duplicates,
            "elapsed": elapsed,
            "files_seen": sum(len(g) for g in groups.values()),
            "size_groups": len(buckets),
            "files_full_hashed": len(futures),
            "workers": self.max_workers,
        }


def scan_folder(folder: str, max_workers: int = 4) -> dict:
    """One-shot convenience wrapper around DuplicateScanner."""
    scanner = DuplicateScanner(max_workers=max_workers)
    return scanner.scan(folder)


# ---------------------------------------------------------------------------
# FR-2.4 : benchmark 1 vs 2 vs 4 worker threads
# ---------------------------------------------------------------------------
def run_benchmark(folder: str, worker_counts=(1, 2, 4)) -> dict[int, float]:
    """Time a full pipeline pass per worker count -> {workers: seconds}."""
    results = {}
    for n in worker_counts:
        results[n] = scan_folder(folder, max_workers=n)["elapsed"]
    return results


# ---------------------------------------------------------------------------
# FR-2.4 : safe duplicate deletion (never touches hard links / originals)
# ---------------------------------------------------------------------------
def delete_duplicates(duplicates: dict[str, list[str]],
                      keep: str = "first") -> list[dict]:
    """Delete all copies of each duplicate set except the keeper.

    keep="first" retains the first path found (the original); every other
    path is reclaimed. Returns per-file results for the UI table.
    Hard links were already excluded at the inode stage, so no system file
    that shares an inode with the keeper can ever be reached from here.
    """
    results = []
    for paths in duplicates.values():
        ordered = list(paths)
        victims = ordered[1:] if keep == "first" else ordered[:-1]
        for path in victims:
            try:
                freed = os.stat(path).st_size  # read size before unlinking
                os.remove(path)
                results.append({"path": path, "status": "deleted",
                                "freed_bytes": freed})
            except FileNotFoundError:
                results.append({"path": path, "status": "already gone",
                                "freed_bytes": 0})
            except PermissionError:
                results.append({"path": path, "status": "permission denied",
                                "freed_bytes": 0})
            except OSError as exc:
                results.append({"path": path, "status": f"error: {exc}",
                                "freed_bytes": 0})
    return results


if __name__ == "__main__":
    # Quick manual test:  python create_demo_data.py && python storage_profiler.py
    target = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo_folder")
    if not os.path.isdir(target):
        raise SystemExit("Run create_demo_data.py first to build ./demo_folder")
    for workers, secs in run_benchmark(target).items():
        print(f"{workers} worker(s): {secs:.3f} s")
    dupes = scan_folder(target)["duplicates"]
    total_sets = len(dupes)
    extra = sum(len(p) - 1 for p in dupes.values())
    print(f"duplicate sets: {total_sets}, reclaimable copies: {extra}")
