# 🛰️ autoindex-dl
### Async + aria2 autoindex mirroring toolkit

> Enable GPT-5-Codex (Preview) for all clients ✅

This project packages two complementary ways to mirror Apache/Nginx autoindex trees to your local disk:

- **`autoindex-dl`** – asyncio-powered downloader with smart concurrency, resume support, and colorized progress bars.
- **`autoindex-dl-aria2`** – classic crawler that hands downloads to `aria2c` when you prefer its retry logic and metalink support.

Both CLIs now ship from a single distributable package meant to live at [github.com/tekk/autoindex-dl](https://github.com/tekk/autoindex-dl).

---

## 1. Install

```bash
pipx install autoindex-dl
# or work from source
pip install -e .
```

> ℹ️ `autoindex-dl` is not yet published on PyPI (manual install required today).

---

## 2. Usage

### Async engine (default)

```bash
autoindex-dl https://example.org/dir/ --dest ./mirror --concurrency auto
```

- Auto-detects optimal concurrency (HDD ➜ 1, SSD/NVMe ➜ 4 on Linux).
- Resumes partial `.part` files and keeps a live per-file progress bar.
- Prints overall stats on exit, even after `Ctrl+C`.

### aria2 hand-off

```bash
autoindex-dl-aria2 --url https://example.org/dir/ --dest ./mirror --delay 0.5
```

- Delegates downloads to `aria2c` with SSL checks disabled (mirrors sketchy indexes).
- Skips files that already exist locally.
- Accepts extra flags: `--extra-aria2-arg "--timeout=60"`

---

## 3. Development

- Python 3.10+
- Install deps: `pip install -r requirements.txt`
- Lint: `ruff check`
- Run async CLI directly: `/home/tekk/dev/the-eye/.venv/bin/python -m autoindex_dl.async_cli`

---

## 4. Roadmap

- 📦 Publish to PyPI so `pipx install autoindex-dl` works end-to-end.
- 🧪 Add integration tests for iterative resume scenarios.
- 🔌 Optional GUI in the style of aria2 web consoles.

---

## Credits

Created by [@tekk](https://github.com/tekk). Contributions and issues welcome!
