"""Shared utilities: logging, command execution, resumable download, state, hashing."""
import json
import logging
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

LOG = logging.getLogger("seqall")

BYTE_UNITS = ["B", "KB", "MB", "GB", "TB", "PB"]


def human_bytes(n):
    """Return a human readable byte count."""
    if n is None:
        return "NA"
    try:
        n = float(n)
    except (TypeError, ValueError):
        return "NA"
    for u in BYTE_UNITS:
        if n < 1024 or u == BYTE_UNITS[-1]:
            if u == "B":
                return f"{int(n)} {u}"
            return f"{n:.2f} {u}"
        n /= 1024


def now_iso():
    return datetime.now().isoformat(timespec="seconds")


def setup_logger(level="INFO", log_file=None):
    LOG.handlers.clear()
    LOG.setLevel(getattr(logging, str(level).upper(), logging.INFO))
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", "%Y-%m-%d %H:%M:%S")
    sh = logging.StreamHandler(sys.stderr)
    sh.setFormatter(fmt)
    LOG.addHandler(sh)
    if log_file:
        fh = logging.FileHandler(log_file, encoding="utf-8")
        fh.setFormatter(fmt)
        LOG.addHandler(fh)
    return LOG


def which(cmd):
    return shutil.which(cmd)


def run_cmd(cmd, timeout=3600, check=True, capture=True, cwd=None, env=None):
    """Run a command (list or str). Returns the CompletedProcess."""
    if isinstance(cmd, str):
        import shlex
        cmd = shlex.split(cmd)
    LOG.debug("RUN: %s", " ".join(cmd))
    proc = subprocess.run(
        cmd,
        cwd=cwd,
        env=env,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
        timeout=timeout,
    )
    if check and proc.returncode != 0:
        err = proc.stderr.decode(errors="replace") if proc.stderr else ""
        raise RuntimeError(
            "Command failed (%d): %s\n%s" % (proc.returncode, " ".join(cmd), err[:3000])
        )
    return proc


def download_url(url, dest, retries=3, timeout=60, resume=True):
    """Download a URL to dest with resume support. Prefers curl, falls back to urllib."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    curl = which("curl")
    if curl:
        try:
            return _curl_download(curl, url, dest, retries, timeout, resume)
        except Exception as e:  # noqa: BLE001
            # Windows Schannel can fail CRL checks; fall back to urllib rather
            # than abandoning a download that stdlib can handle.
            LOG.warning("curl unavailable for %s (%s); falling back to urllib", url, e)
    return _urllib_download(url, dest, retries, timeout, resume)


def _curl_download(curl, url, dest, retries, timeout, resume):
    for i in range(1, retries + 1):
        tmp = Path(str(dest) + ".part")
        cmd = [curl, "-L", "--fail", "--silent", "--show-error", "--retry", "3", "-o", str(tmp)]
        if resume and dest.exists() and dest.stat().st_size > 0:
            cmd += ["-C", "-"]
        cmd.append(url)
        try:
            run_cmd(cmd, timeout=(timeout * retries) if timeout else None, check=True)
            if tmp.exists():
                tmp.replace(dest)
            if dest.exists() and dest.stat().st_size > 0:
                return dest
            raise RuntimeError("empty file produced")
        except Exception as e:  # noqa: BLE001
            LOG.warning("curl attempt %d/%d failed: %s", i, retries, e)
            time.sleep(2)
    raise RuntimeError("curl failed after %d attempts: %s" % (retries, url))


def _urllib_download(url, dest, retries, timeout, resume):
    for i in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "seqall/1.0"})
            offset = 0
            if resume and dest.exists() and dest.stat().st_size > 0:
                offset = dest.stat().st_size
                req.add_header("Range", "bytes=%d-" % offset)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                # Some servers ignore Range and reply 200 with the whole file.
                # Appending in that case would corrupt the download.
                resumed = bool(offset) and getattr(resp, "status", 200) == 206
                mode = "ab" if resumed else "wb"
                if offset and not resumed:
                    LOG.warning("server ignored Range for %s; restarting download", url)
                with open(dest, mode) as f:
                    while True:
                        buf = resp.read(1024 * 1024)
                        if not buf:
                            break
                        f.write(buf)
            if dest.stat().st_size == 0:
                raise RuntimeError("empty file")
            return dest
        except Exception as e:  # noqa: BLE001
            LOG.warning("urllib attempt %d/%d failed: %s", i, retries, e)
            time.sleep(2)
    raise RuntimeError("download failed: %s" % url)


def file_sha256(path, chunk=1 << 20):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def load_state(path):
    p = Path(path)
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return {}
    return {}


def save_state(path, state):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(p)


def http_get_json(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "seqall/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def http_get_text(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "seqall/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8")


def net_ok(host="https://www.ncbi.nlm.nih.gov", timeout=10):
    try:
        socket.setdefaulttimeout(timeout)
        urllib.request.urlopen(host, timeout=timeout)
        return True
    except Exception:  # noqa: BLE001
        return False


def parse_size(s):
    """Parse a human size string like '5G', '500M', '1024' into bytes."""
    if s is None:
        return None
    s = str(s).strip().upper()
    if not s:
        return None
    units = {"B": 1, "K": 1024, "KB": 1024, "M": 1024 ** 2, "MB": 1024 ** 2,
             "G": 1024 ** 3, "GB": 1024 ** 3, "T": 1024 ** 4, "TB": 1024 ** 4}
    m = re.match(r"^(\d+(?:\.\d+)?)\s*([KMGT]?B?)$", s)
    if not m:
        return None
    return int(float(m.group(1)) * units.get(m.group(2), 1))


def iter_concurrent(items, worker, max_workers, on_done):
    """Run worker over items; if max_workers>1 use threads (on_done is serialized)."""
    if not items:
        return
    if not max_workers or max_workers <= 1:
        for it in items:
            on_done(worker(it))
        return
    from concurrent.futures import ThreadPoolExecutor, as_completed
    max_workers = max(1, min(max_workers, len(items)))
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futs = [ex.submit(worker, it) for it in items]
        for f in as_completed(futs):
            try:
                on_done(f.result())
            except Exception as e:  # noqa: BLE001
                LOG.warning("worker raised: %s", e)
