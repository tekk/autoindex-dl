"""aria2-based CLI for autoindex-dl."""

import argparse
import os
import posixpath
import subprocess
import sys
import time
from collections import deque
from urllib.parse import urljoin, urlparse, urlunparse, urldefrag, unquote

import requests
from bs4 import BeautifulSoup

# Suppress "InsecureRequestWarning" due to verify=False
requests.packages.urllib3.disable_warnings(  # type: ignore[attr-defined]
    requests.packages.urllib3.exceptions.InsecureRequestWarning  # type: ignore[attr-defined]
)


def normalize_dir_url(url: str) -> str:
    u = urlparse(urldefrag(url)[0])
    path = u.path if u.path.endswith('/') else u.path + '/'
    return urlunparse((u.scheme, u.netloc, path, u.params, u.query, ''))


def fetch_html(url: str, timeout: int = 25) -> str:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
        )
    }
    r = requests.get(url, headers=headers, timeout=timeout, verify=False)
    r.raise_for_status()
    return r.text


def is_same_subtree(url: str, base_root: str) -> bool:
    return url.startswith(base_root)


def extract_links(base_url: str, html: str) -> tuple[list[str], list[str]]:
    soup = BeautifulSoup(html, "html.parser")

    dirs, files = [], []
    seen = set()
    base_parsed = urlparse(base_url)
    base_path = base_parsed.path.rstrip("/")

    for anchor in soup.find_all("a", href=True):
        raw_href = anchor.get("href")
        if not isinstance(raw_href, str):
            continue
        href = raw_href.strip()
        if not href or href.startswith("#"):
            continue
        low = href.lower()
        if low.startswith(("mailto:", "javascript:")):
            continue

        full = urljoin(base_url, href)
        full, _ = urldefrag(full)

        if full in seen:
            continue

        parsed = urlparse(full)
        rel_path = parsed.path.rstrip("/")
        if parsed.query and rel_path == base_path:
            continue

        seen.add(full)

        tail = unquote(posixpath.basename(parsed.path.rstrip('/')))
        if tail in ("..", "."):
            continue

        if full.endswith("/"):
            dirs.append(full)
        else:
            files.append(full)

    return dirs, files


def ensure_local_dir(root_dest: str, rel_dir: str) -> str:
    local_dir = os.path.join(root_dest, *[p for p in rel_dir.split('/') if p])
    os.makedirs(local_dir, exist_ok=True)
    return local_dir


def url_to_relpath(url: str, base_root: str) -> str:
    u = urlparse(url)
    b = urlparse(base_root)
    if (u.scheme, u.netloc) != (b.scheme, b.netloc):
        raise ValueError("URL outside base host")
    if not u.path.startswith(b.path):
        raise ValueError("URL outside base path")
    rel = u.path[len(b.path):]
    return rel


def filename_from_url(file_url: str) -> str:
    parsed = urlparse(file_url)
    name = posixpath.basename(parsed.path)
    return name or "downloaded.file"


def aria2_download(file_url: str, dest_dir: str, filename: str, extra_args: list[str] | None) -> int:
    args = [
        "aria2c",
        "--check-certificate=false",
        "--split=1",
        "--max-connection-per-server=1",
        "--max-concurrent-downloads=1",
        "--auto-file-renaming=false",
        "--dir", dest_dir,
        "--out", filename,
        file_url,
    ]
    if extra_args:
        args[1:1] = extra_args

    print(f"> aria2c: {file_url}\n  -> {os.path.join(dest_dir, filename)}")
    proc = subprocess.run(args)
    return proc.returncode


def check_aria2() -> None:
    try:
        subprocess.run(
            ["aria2c", "--version"],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("Error: 'aria2c' not found in PATH. Please install aria2.", file=sys.stderr)
        sys.exit(2)


def crawl_and_download(base_url: str, dest_root: str, delay: float, extra_aria2: list[str]) -> None:
    base_root = normalize_dir_url(base_url)
    check_aria2()

    visited_dirs: set[str] = set()
    q: deque[str] = deque([base_root])

    while q:
        current_dir = normalize_dir_url(q.popleft())
        if current_dir in visited_dirs:
            continue
        visited_dirs.add(current_dir)
        rel_dir = url_to_relpath(current_dir, base_root)
        ensure_local_dir(dest_root, rel_dir)

        try:
            html = fetch_html(current_dir)
        except Exception as e:
            print(f"Failed to fetch {current_dir}: {e}", file=sys.stderr)
            continue

        subdirs, files = extract_links(current_dir, html)

        for d in subdirs:
            if is_same_subtree(d, base_root):
                q.append(d)

        for f in files:
            if not is_same_subtree(f, base_root):
                continue

            file_rel = url_to_relpath(f, base_root)
            parent_rel = posixpath.dirname(file_rel)
            target_dir = ensure_local_dir(dest_root, parent_rel)

            filename = filename_from_url(f)
            target_path = os.path.join(target_dir, filename)

            # Skip download if file already exists locally
            if os.path.exists(target_path):
                print(f"Skip existing: {target_path}")
                continue

            rc = aria2_download(f, target_dir, filename, extra_aria2)
            if rc != 0:
                print(f"aria2c failed (exit {rc}) for {f}", file=sys.stderr)

            if delay > 0:
                time.sleep(delay)


def main():
    parser = argparse.ArgumentParser(
        description="Recursively mirror an Apache/Nginx directory listing using aria2c (SSL cert check disabled). Skips existing files."
    )
    parser.add_argument(
        "--url", "-u", required=True,
        help="Base URL of the directory listing (e.g., https://example.org/path/)"
    )
    parser.add_argument(
        "--dest", "-d", default="mirror",
        help="Destination root directory (will be created if missing)."
    )
    parser.add_argument(
        "--delay", type=float, default=0.4,
        help="Pause (seconds) between downloads."
    )
    parser.add_argument(
        "--extra-aria2-arg", action="append", default=[],
        help="Extra aria2c args. Use multiple times, e.g., --extra-aria2-arg='--timeout=60'"
    )
    args = parser.parse_args()

    dest_root = os.path.abspath(args.dest)
    os.makedirs(dest_root, exist_ok=True)

    try:
        crawl_and_download(args.url, dest_root, args.delay, args.extra_aria2_arg)
    except KeyboardInterrupt:
        print("\nInterrupted by user.", file=sys.stderr)
        sys.exit(130)


__all__ = [
    "aria2_download",
    "check_aria2",
    "crawl_and_download",
    "extract_links",
    "filename_from_url",
    "main",
    "normalize_dir_url",
]


if __name__ == "__main__":
    main()
