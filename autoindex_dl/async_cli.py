"""Asynchronous mirroring CLI used by the ``autoindex-dl`` package."""

import argparse
import asyncio
import atexit
import math
import os
import platform
import re
import signal
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Tuple, List, Set, Optional, Union
from urllib.parse import urljoin, urlparse, urlunparse, urldefrag, unquote, urlsplit

import aiohttp
from aiohttp import ClientSession
from bs4 import BeautifulSoup

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)

CHUNK = 1 << 15  # 32 KiB

# --------------------- Color / UI helpers ---------------------

class Palette:
    def __init__(self):
        self.enable = sys.stdout.isatty() and ("NO_COLOR" not in os.environ)
        def code(s: str) -> str:
            return s if self.enable else ""
        self.reset = code("\x1b[0m")
        self.bold = code("\x1b[1m")
        self.dim = code("\x1b[2m")
        self.red = code("\x1b[31m")
        self.green = code("\x1b[32m")
        self.yellow = code("\x1b[33m")
        self.blue = code("\x1b[34m")
        self.magenta = code("\x1b[35m")
        self.cyan = code("\x1b[36m")
        self.gray = code("\x1b[90m")

    def wrap(self, s: str, *styles: str) -> str:
        if not self.enable or not styles:
            return s
        return "".join(styles) + s + self.reset

C = Palette()

def human(n: Optional[float]) -> str:
    if n is None:
        return "?"
    units = ["B", "KiB", "MiB", "GiB", "TiB"]
    i = 0
    n = float(n)
    while n >= 1024 and i < len(units) - 1:
        n /= 1024.0
        i += 1
    return f"{n:.1f} {units[i]}"

def term_cols() -> int:
    try:
        return os.get_terminal_size().columns
    except Exception:
        return 80

def status_line(text: str):
    cols = max(20, term_cols())
    if len(text) > cols:
        text = text[:cols - 1]
    sys.stdout.write("\r" + text)
    sys.stdout.flush()

def clear_status():
    sys.stdout.write("\r" + " " * term_cols() + "\r")
    sys.stdout.flush()

def progress_bar(prefix: str, done: int, total: Optional[int], rate_bps: Optional[float]):
    bar_width = 30
    if total and total > 0:
        pct = min(1.0, done / total)
        filled = int(math.floor(bar_width * pct))
        bar_fill = "#" * filled
        bar_empty = "-" * (bar_width - filled)
        bar = C.wrap(bar_fill, C.green) + C.wrap(bar_empty, C.dim)
        pct_txt = f"{pct*100:6.2f}%"
        total_txt = human(total)
    else:
        bar = C.wrap("." * bar_width, C.dim)
        pct_txt = "  ? %"
        total_txt = "?"

    rate_txt = f"{human(rate_bps)}/s" if rate_bps is not None else "?/s"
    left = f"{C.wrap(prefix, C.bold)} [{bar}] {C.wrap(pct_txt, C.cyan)}  {human(done)} / {total_txt}  {C.wrap(rate_txt, C.yellow)}"
    status_line(left)

# --------------------- Stats ---------------------

@dataclass
class Stats:
    started_ts: float = field(default_factory=time.time)
    discovered_files: int = 0
    discovered_dirs: int = 0
    enqueued_files: int = 0
    skipped_existing: int = 0
    completed: int = 0
    failed: int = 0
    resumed: int = 0
    bytes_downloaded: int = 0
    lock: asyncio.Lock = field(default_factory=asyncio.Lock, repr=False)

    async def inc(self, attr: str, delta: int = 1):
        async with self.lock:
            setattr(self, attr, getattr(self, attr) + delta)

    async def add_bytes(self, n: int):
        async with self.lock:
            self.bytes_downloaded += n

    def snapshot(self):
        return dict(
            started_ts=self.started_ts,
            discovered_files=self.discovered_files,
            discovered_dirs=self.discovered_dirs,
            enqueued_files=self.enqueued_files,
            skipped_existing=self.skipped_existing,
            completed=self.completed,
            failed=self.failed,
            resumed=self.resumed,
            bytes_downloaded=self.bytes_downloaded,
            elapsed=time.time() - self.started_ts,
        )

STATS = Stats()

def print_overall_stats():
    snap = STATS.snapshot()
    clear_status()
    print(C.wrap("=== Overall statistics ===", C.bold, C.blue))
    print(f"Elapsed: {snap['elapsed']:.2f}s")
    print(f"Directories discovered: {snap['discovered_dirs']}")
    print(f"Files discovered: {snap['discovered_files']}")
    print(f"Files enqueued: {snap['enqueued_files']}")
    print(C.wrap(f"Files resumed: {snap['resumed']}", C.yellow))
    print(C.wrap(f"Files completed: {snap['completed']}", C.green))
    print(C.wrap(f"Files skipped (existing): {snap['skipped_existing']}", C.cyan))
    print(C.wrap(f"Files failed: {snap['failed']}", C.red))
    print(f"Bytes downloaded this run: {human(snap['bytes_downloaded'])}")

_stats_printer_registered = False

def ensure_stats_printer_registered():
    global _stats_printer_registered
    if not _stats_printer_registered:
        atexit.register(print_overall_stats)
        _stats_printer_registered = True

# --------------------- Core ---------------------

def normalize_dir_url(url: str) -> str:
    u = urlparse(urldefrag(url)[0])
    path = u.path if u.path.endswith("/") else (u.path + "/")
    return urlunparse((u.scheme, u.netloc, path, u.params, u.query, ""))

def is_same_subtree(url: str, base_root: str) -> bool:
    return url.startswith(base_root)

def relpath_from_url(url: str, base_root: str) -> str:
    u = urlparse(url)
    b = urlparse(base_root)
    if (u.scheme, u.netloc) != (b.scheme, b.netloc):
        raise ValueError("URL outside base host")
    if not u.path.startswith(b.path):
        raise ValueError("URL outside base path")
    return u.path[len(b.path):]

async def fetch_html(session: ClientSession, url: str) -> str:
    async with session.get(url) as r:
        r.raise_for_status()
        return await r.text()

def parse_index(base_url: str, html: str) -> Tuple[List[str], List[str]]:
    soup = BeautifulSoup(html, "html.parser")
    dirs, files, seen = [], [], set()
    for anchor in soup.find_all("a", href=True):
        raw_href = anchor.get("href")
        if not isinstance(raw_href, str):
            continue
        href = raw_href.strip()
        if not href or href.startswith("#"):
            continue
        if href.lower().startswith(("mailto:", "javascript:")):
            continue
        full = urljoin(base_url, href)
        full, _ = urldefrag(full)
        if full in seen:
            continue
        seen.add(full)
        name = unquote(Path(urlsplit(full).path).name)
        if name in (".", ".."):
            continue
        if full.endswith("/"):
            dirs.append(full)
        else:
            files.append(full)
    return dirs, files

def ensure_local_dir(dest_root: Path, rel_dir: str) -> Path:
    local_dir = dest_root.joinpath(*[p for p in Path(rel_dir).parts if p])
    local_dir.mkdir(parents=True, exist_ok=True)
    return local_dir

def filename_from_url(file_url: str) -> str:
    name = Path(urlsplit(file_url).path).name
    return name or "downloaded.file"

async def head_or_get_size(session: ClientSession, url: str) -> Tuple[Optional[int], bool]:
    size = None
    accept_ranges = False
    try:
        async with session.head(url) as r:
            if 200 <= r.status < 400:
                cl = r.headers.get("Content-Length")
                size = int(cl) if cl and cl.isdigit() else None
                accept_ranges = r.headers.get("Accept-Ranges", "").lower() == "bytes"
                return size, accept_ranges
    except Exception:
        pass
    headers = {"Range": "bytes=0-0"}
    try:
        async with session.get(url, headers=headers) as r:
            if r.status in (200, 206):
                cr = r.headers.get("Content-Range")
                if cr and "bytes" in cr and "/" in cr:
                    try:
                        size = int(cr.split("/")[-1])
                    except ValueError:
                        size = None
                else:
                    cl = r.headers.get("Content-Length")
                    size = int(cl) if cl and cl.isdigit() else None
                accept_ranges = (r.status == 206)
    except Exception:
        pass
    return size, accept_ranges

async def download_one(session: ClientSession, file_url: str, dest_root: Path, base_root_url: str) -> None:
    rel = relpath_from_url(file_url, normalize_dir_url(base_root_url))
    local_parent = ensure_local_dir(dest_root, str(Path(rel).parent))
    filename = filename_from_url(file_url)
    final_path = local_parent / filename
    part_path = final_path.with_suffix(final_path.suffix + ".part")

    if final_path.exists():
        await STATS.inc("skipped_existing")
        print(C.wrap(f"Skip existing: {final_path}", C.cyan))
        return

    total_size, can_range = await head_or_get_size(session, file_url)
    resume_at = 0
    if part_path.exists():
        try:
            resume_at = part_path.stat().st_size
        except OSError:
            resume_at = 0

    if resume_at > 0:
        await STATS.inc("resumed")

    if total_size is not None and resume_at >= total_size:
        try:
            part_path.replace(final_path)
        except Exception:
            pass
        await STATS.inc("completed")
        print(C.wrap(f"Completed previously: {final_path}", C.green))
        return

    headers = {}
    mode = "wb"
    if resume_at > 0 and can_range:
        headers["Range"] = f"bytes={resume_at}-"
        mode = "ab"
    elif resume_at > 0 and not can_range:
        resume_at = 0
        try:
            part_path.unlink(missing_ok=True)
        except Exception:
            pass

    start_ts = time.time()
    last_ts = start_ts
    downloaded_this_run = 0
    current_done = resume_at

    try:
        async with session.get(file_url, headers=headers) as resp:
            resp.raise_for_status()
            if resp.status == 206:
                cr = resp.headers.get("Content-Range", "")
                if "bytes" in cr and "/" in cr:
                    try:
                        total_size = int(cr.split("/")[-1])
                    except Exception:
                        pass
            with part_path.open(mode) as f:
                async for chunk in resp.content.iter_chunked(CHUNK):
                    if not chunk:
                        continue
                    f.write(chunk)
                    n = len(chunk)
                    downloaded_this_run += n
                    current_done += n
                    now = time.time()
                    dt = max(1e-6, now - last_ts)
                    rate = n / dt
                    last_ts = now
                    prefix = f"Downloading: {final_path.name}"
                    progress_bar(prefix, current_done, total_size, rate)

        part_path.replace(final_path)
        clear_status()
        elapsed = max(0.001, time.time() - start_ts)
        avg_rate = downloaded_this_run / elapsed
        print(C.wrap("Done:", C.green), f"{final_path} ({human(current_done)} at {human(avg_rate)}/s)")
        await STATS.inc("completed")
        await STATS.add_bytes(downloaded_this_run)
    except Exception as e:
        clear_status()
        print(C.wrap("Failed:", C.red), f"{file_url} -> {e}")
        await STATS.inc("failed")

async def crawl_autoindex(session: ClientSession, base_url: str, dest_root: Path, sem: asyncio.Semaphore):
    base_root = normalize_dir_url(base_url)
    visited: Set[str] = set()
    q: asyncio.Queue[str] = asyncio.Queue()
    await q.put(base_root)

    async def worker_download(file_url: str):
        async with sem:
            await download_one(session, file_url, dest_root, base_root)

    download_tasks: List[asyncio.Task] = []

    while not q.empty():
        current = normalize_dir_url(await q.get())
        if current in visited:
            continue
        visited.add(current)
        try:
            html = await fetch_html(session, current)
        except Exception as e:
            print(C.wrap("Index fetch failed:", C.red), f"{current} -> {e}")
            continue
        subdirs, files = parse_index(current, html)
        if subdirs:
            await STATS.inc("discovered_dirs", len(subdirs))
        if files:
            await STATS.inc("discovered_files", len(files))
        for d in subdirs:
            if is_same_subtree(d, base_root):
                await q.put(d)
        for f in files:
            if is_same_subtree(f, base_root):
                await STATS.inc("enqueued_files")
                download_tasks.append(asyncio.create_task(worker_download(f)))
    if download_tasks:
        await asyncio.gather(*download_tasks)

# --------------------- Concurrency auto-detection ---------------------

_LINUX_DEV_BASENAME_RE = re.compile(r"""
    ^(?:
        (?:/dev/(?P<dm>dm-\d+))|
        (?:/dev/(?P<mapper>mapper/.+))|
        (?:/dev/(?P<nvme>nvme\d+n\d+)(?:p\d+)?)|
        (?:/dev/(?P<sd>[a-z]{3})(?:\d+)?)|
        (?:/dev/(?P<vd>vd[a-z])(?:\d+)?)|
        (?:/dev/(?P<mmc>mmcblk\d+)(?:p\d+)?)|
        (?:/dev/(?P<loop>loop\d+))
    )$
""", re.X)


def _linux_block_base(dev_path: str) -> Optional[str]:
    m = _LINUX_DEV_BASENAME_RE.match(dev_path)
    if not m:
        return None
    gd = m.groupdict()
    for key in ("nvme", "sd", "vd", "mmc", "loop", "dm"):
        if gd.get(key):
            return gd[key]
    # mapper typically points to dm-X
    if gd.get("mapper"):
        # try to resolve to dm-X
        try:
            real = os.path.realpath(dev_path)
            m2 = _LINUX_DEV_BASENAME_RE.match(real)
            if m2 and m2.group("dm"):
                return m2.group("dm")
        except Exception:
            return None
    return None

def _linux_find_mount_device(path: Path) -> Optional[str]:
    target = str(path.resolve())
    mount_device = None
    mount_point_len = -1
    try:
        with open("/proc/mounts", "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                parts = line.split()
                if len(parts) < 2:
                    continue
                dev, mnt = parts[0], parts[1]
                if target.startswith(mnt) and len(mnt) > mount_point_len:
                    mount_point_len = len(mnt)
                    mount_device = dev
    except Exception:
        return None
    return mount_device

def detect_default_concurrency(dest_root: Path) -> Tuple[int, str]:
    """
    Returns (concurrency, note). HDD -> 1, SSD -> 4.
    Linux: attempt to detect rotational via /sys/block/*/queue/rotational.
    Other OS: default to 4.
    """
    sysname = platform.system()
    # Default for unknown: SSD-like
    fallback = (4, "Unknown device type; defaulting to SSD-optimized concurrency 4")
    if sysname != "Linux":
        return fallback

    dev = _linux_find_mount_device(dest_root)
    if not dev or not dev.startswith("/dev/"):
        return fallback

    base = _linux_block_base(dev)
    if not base:
        return fallback

    # Heuristic for NVMe/mmc: usually non-rotational
    if base.startswith("nvme") or base.startswith("mmc"):
        return (4, f"Detected {base} (NVMe/eMMC); using SSD-optimized concurrency 4")

    rot_path = f"/sys/block/{base}/queue/rotational"
    try:
        with open(rot_path, "r") as f:
            val = f.read().strip()
        if val == "1":
            return (1, f"Detected {base} rotational HDD; using concurrency 1")
        elif val == "0":
            return (4, f"Detected {base} non-rotational SSD; using concurrency 4")
    except Exception:
        pass

    return fallback

# --------------------- Runner ---------------------

async def amain(
    url: str,
    dest: Optional[Path],
    concurrency: Union[int, str],
    connect_timeout: int,
    read_timeout: int,
):
    ensure_stats_printer_registered()
    dest_root = dest or Path.cwd()
    dest_root.mkdir(parents=True, exist_ok=True)

    if isinstance(concurrency, str) and concurrency == "auto":
        conc, note = detect_default_concurrency(dest_root)
        print(C.wrap("[concurrency auto] ", C.blue) + note)
        concurrency = conc
    elif isinstance(concurrency, int):
        pass
    else:
        # safety
        concurrency = 4

    timeout = aiohttp.ClientTimeout(total=None, connect=connect_timeout, sock_connect=connect_timeout, sock_read=read_timeout)
    connector = aiohttp.TCPConnector(ssl=False, limit=max(1, int(concurrency)) * 4)  # ssl=False -> disable verification
    headers = {"User-Agent": USER_AGENT}

    async with aiohttp.ClientSession(timeout=timeout, connector=connector, headers=headers) as session:
        sem = asyncio.Semaphore(max(1, int(concurrency)))
        await crawl_autoindex(session, url, dest_root, sem)

def parse_concurrency(value: str) -> Union[int, str]:
    v = value.strip().lower()
    if v == "auto":
        return "auto"
    try:
        i = int(v)
        if i < 1:
            raise ValueError
        return i
    except ValueError:
        raise argparse.ArgumentTypeError("concurrency must be a positive integer or 'auto'")

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Async recursive mirroring with resume, progress bar, colors, and final stats. "
                    "Optimal defaults: HDD -> concurrency 1, SSD/NVMe -> concurrency 4."
    )
    p.add_argument("url", help="Base URL of the directory listing (e.g., https://example.org/dir/)")
    p.add_argument("--dest", "-d", type=Path, default=None, help="Destination directory (default: current)")
    p.add_argument("--concurrency", "-c", type=parse_concurrency, default="auto",
                   help="Concurrent downloads: positive integer or 'auto' (default: auto). "
                        "Auto picks 1 for HDD, 4 for SSD/NVMe on Linux; otherwise 4.")
    p.add_argument("--connect-timeout", type=int, default=30, help="Connection timeout (default: 30s)")
    p.add_argument("--read-timeout", type=int, default=600, help="Read timeout (default: 600s)")
    return p.parse_args()

def install_signal_handlers(loop: asyncio.AbstractEventLoop):
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, loop.stop)
        except NotImplementedError:
            pass

def main():
    args = parse_args()
    base_url = normalize_dir_url(args.url)
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    install_signal_handlers(loop)
    try:
        loop.run_until_complete(amain(base_url, args.dest, args.concurrency, args.connect_timeout, args.read_timeout))
    except KeyboardInterrupt:
        pass
    finally:
        try:
            pending = asyncio.all_tasks(loop)
            for t in pending:
                t.cancel()
            if pending:
                loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
        except Exception:
            pass
        loop.close()

__all__ = [
    "amain",
    "detect_default_concurrency",
    "main",
    "parse_args",
    "parse_concurrency",
]


if __name__ == "__main__":
    main()
