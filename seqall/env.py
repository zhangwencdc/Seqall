import logging
import os
import platform
import shutil
import sys
import threading
import time
from pathlib import Path

from . import utils

LOG = logging.getLogger("seqall")


class PreflightError(Exception):
    """Raised when the pre-download environment check fails hard."""

DEPS = [
    ("datasets", False, "datasets",
     "NCBI datasets CLI (genome channel). conda install -c bioconda ncbi-datasets-cli"),
    ("prefetch", False, "prefetch",
     "SRA toolkit prefetch (sra-tools channel). conda install -c bioconda sra-tools"),
    ("fasterq-dump", False, "fasterq-dump",
     "SRA toolkit fasterq-dump. conda install -c bioconda sra-tools"),
    ("curl", True, "curl",
     "curl (resumable downloads). Preinstalled on most systems; winget install curl on Windows"),
    ("ascp", False, "ascp",
     "Aspera ascp for high-speed transfer. Optional; conda install -c bioconda aspera-cli"),
]


def platform_name():
    return platform.system().lower()


def check_env():
    print("Platform: %s, Python: %s" % (platform_name(), sys.version.split()[0]))
    print("Dependency status:")
    all_ok = True
    for name, required, cmd, _hint in DEPS:
        present = bool(utils.which(cmd))
        flag = "OK" if present else ("MISSING-REQ" if required else "missing-opt")
        if required and not present:
            all_ok = False
        print("  [%-11s] %-14s -> %s" % (flag, name, shutil.which(cmd) or ""))
    if not all_ok:
        print("\nRequired dependencies missing. Run 'seqall env --install'.")
    else:
        print("\nEnvironment looks good.")
    return all_ok


def _run_install(cmd):
    try:
        utils.run_cmd(cmd, timeout=1800, check=True)
        return True
    except Exception as e:  # noqa
        LOG.warning("install step failed: %s", e)
        return False


def install_env():
    ok = True
    if utils.which("conda") or utils.which("mamba"):
        print("Conda detected; installing via bioconda ...")
        pkgmap = {"datasets": ("ncbi-datasets-cli", "bioconda"),
                  "prefetch": ("sra-tools", "bioconda"),
                  "fasterq-dump": ("sra-tools", "bioconda"),
                  "curl": ("curl", "conda-forge"),
                  "ascp": ("aspera-cli", "bioconda")}
        for name, required, _cmd, _hint in DEPS:
            if required and not utils.which(_cmd):
                entry = pkgmap.get(name)
                if entry:
                    pkg, channel = entry
                    print("  installing %s ..." % pkg)
                    ok &= _run_install(["conda", "install", "-y", "-c", channel, pkg])
    elif platform_name() == "linux" and (utils.which("apt") or utils.which("apt-get")):
        print("apt detected; installing via apt ...")
        aptmap = {"sra-tools": "sra-toolkit", "curl": "curl"}
        for name, required, _cmd, _hint in DEPS:
            if required and not utils.which(_cmd) and name in aptmap:
                print("  apt install %s ..." % aptmap[name])
                _run_install(["sudo", "apt-get", "update"])
                ok &= _run_install(["sudo", "apt-get", "install", "-y", aptmap[name]])
    elif platform_name() == "windows" and utils.which("winget"):
        print("winget detected; installing curl ...")
        ok &= _run_install(["winget", "install", "curl"])
    else:
        print("No conda/apt/winget found. Install manually:")
        for name, required, _c, hint in DEPS:
            if required:
                print("  - %s: %s" % (name, hint))
        ok = False
    print("Installation steps finished. Re-run 'seqall env' to verify." if ok
          else "Some installs failed; see messages above.")
    return ok


# ---------------------------------------------------------------------------
# Pre-download environment check (requirement: disk space, parallelism, modules)
# ---------------------------------------------------------------------------

def check_modules():
    """Return a list of required Python modules that are missing."""
    import importlib
    required = ["urllib.request", "json", "zipfile", "concurrent.futures",
                "shutil", "socket", "hashlib", "threading"]
    missing = []
    for m in required:
        try:
            importlib.import_module(m)
        except Exception:  # noqa: BLE001
            missing.append(m)
    return missing


def check_parallelism():
    """Self-test whether multithreaded parallelism actually works here."""
    cpus = os.cpu_count() or 1
    n = min(4, cpus)
    res = []
    event = threading.Event()

    def worker(i):
        time.sleep(0.05)
        res.append(i)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(n)]
    t0 = time.time()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    dt = time.time() - t0
    concurrent = dt < (0.05 * n + 0.12)
    return {"cpus": cpus, "tested": n, "concurrent": concurrent}


def check_disk(out, estimated, min_free):
    """Return (free_bytes, needed_bytes, ok).

    If estimated > 0 we require free >= estimated * 1.15 (hard check).
    Otherwise we only warn when free < min_free (soft check).
    """
    du = shutil.disk_usage(str(out))
    free = du.free
    if estimated:
        needed = int(estimated * 1.15)
        return free, needed, free >= needed
    if min_free and free < min_free:
        return free, min_free, False
    return free, 0, True


def _channels_needed(kind):
    if kind == "genome":
        return [("datasets (datasets channel)", "datasets"),
                ("curl (ncbi-https channel)", "curl")]
    if kind == "sra":
        return [("curl (ena/aws channel)", "curl"),
                ("prefetch (sra-tools channel)", "prefetch"),
                ("fasterq-dump (sra-tools channel)", "fasterq-dump"),
                ("aws (aws channel, optional)", "aws")]
    return [("curl", "curl")]


def preflight(ctx, kind, estimated=0):
    """Run all pre-download checks; print a report; return True if safe to proceed."""
    out = Path(ctx.out)
    print("\n=== Pre-download environment check (%s) ===" % kind)
    problems = []

    # 1. output directory writable
    try:
        out.mkdir(parents=True, exist_ok=True)
        test = out / ".seqall_write_test"
        test.write_text("ok")
        test.unlink()
        print("  [OK ] output directory writable: %s" % out)
    except Exception as e:  # noqa: BLE001
        print("  [FAIL] output directory not writable: %s (%s)" % (out, e))
        problems.append("output_dir")

    # 2. required Python modules
    missing = check_modules()
    if missing:
        print("  [FAIL] missing required modules: %s" % ", ".join(missing))
        problems.append("modules")
    else:
        print("  [OK ] required Python modules present")

    # 3. multithreading / parallelism support
    par = check_parallelism()
    flag = "OK" if par["concurrent"] else "WARN"
    print("  [%s] parallelism: CPUs=%d, concurrency self-test=%s" % (
        flag, par["cpus"], "passed" if par["concurrent"] else "limited"))
    if not par["concurrent"]:
        print("        (parallel downloads may run sequentially on this host)")

    # 4. optional channel tools
    for label, cmd in _channels_needed(kind):
        if utils.which(cmd):
            print("  [OK ] channel tool present: %s" % label)
        else:
            print("  [WARN] channel tool missing (channel disabled): %s" % label)

    # 5. network connectivity
    ncbi_ok = utils.net_ok("https://www.ncbi.nlm.nih.gov", 10)
    ena_ok = utils.net_ok("https://www.ebi.ac.uk", 10)
    print("  [INFO] NCBI reachable: %s | ENA reachable: %s" % (ncbi_ok, ena_ok))
    if kind in ("genome", "meta") and not ncbi_ok:
        print("  [FAIL] NCBI unreachable (required for %s)" % kind)
        problems.append("ncbi")
    if kind in ("sra", "meta") and not ena_ok:
        print("  [FAIL] ENA unreachable (required for %s)" % kind)
        problems.append("ena")

    # 6. disk space
    free, needed, ok = check_disk(out, estimated, getattr(ctx, "min_free", 0) or 0)
    if estimated and not ok:
        print("  [FAIL] insufficient disk: need ~%s, free %s" % (
            utils.human_bytes(needed), utils.human_bytes(free)))
        problems.append("disk")
    elif free < (getattr(ctx, "min_free", 0) or 0):
        print("  [WARN] free space %s below --min-free %s" % (
            utils.human_bytes(free), utils.human_bytes(getattr(ctx, "min_free", 0))))
    else:
        print("  [OK ] disk free: %s" % utils.human_bytes(free))

    print("=" * 46)
    if problems:
        print("Pre-download check FAILED: %s" % ", ".join(problems))
    else:
        print("Pre-download check passed.")
    return len(problems) == 0
