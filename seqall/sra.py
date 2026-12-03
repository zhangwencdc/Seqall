"""Raw sequencing data (SRA) download by BioSample / BioProject / run accession."""
import json
import logging
import threading
import urllib.parse
import urllib.request
from pathlib import Path

from . import download, env, report, utils

LOG = logging.getLogger("seqall")

ENA_FIELDS = [
    "run_accession", "study_accession", "secondary_study_accession",
    "sample_accession", "secondary_sample_accession", "experiment_accession",
    "instrument_platform", "library_strategy", "library_source", "library_layout",
    "fastq_ftp", "fastq_md5", "fastq_bytes", "base_count", "read_count",
    "collection_date", "location", "broker_name", "center_name",
    "first_public", "last_updated", "tax_id", "scientific_name",
]

def _ena_search(query, fields, timeout=30):
    url = "https://www.ebi.ac.uk/ena/portal/api/search?result=read_run&query=" + urllib.parse.quote(query) + "&fields=" + ",".join(fields) + "&format=json&limit=100000"
    req = urllib.request.Request(url, headers={"User-Agent": "seqall/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read().decode("utf-8")
    return json.loads(data) if data.strip() else []

def detect_query_field(idv):
    idv = idv.strip()
    if idv.startswith(("SRR", "ERR", "DRR")):
        return "run_accession=%s" % idv
    if idv.startswith(("SRP", "ERP", "DRP")):
        return "study_accession=%s" % idv
    if idv.startswith("PRJ"):
        return "secondary_study_accession=%s" % idv
    if idv.startswith(("SAMN", "SRS", "ERS", "DRS")):
        return "secondary_sample_accession=%s" % idv
    return "(secondary_sample_accession=%s OR secondary_study_accession=%s OR run_accession=%s)" % (idv, idv, idv)

def resolve_runs(idv):
    return _ena_search(detect_query_field(idv), ENA_FIELDS)

def resolve_id_list(ids):
    runs = {}
    for idv in ids:
        idv = idv.strip()
        if not idv or idv.startswith("#"):
            continue
        try:
            for row in resolve_runs(idv):
                runs[row["run_accession"]] = row
        except Exception as e:
            LOG.warning("could not resolve %s: %s", idv, e)
    return list(runs.values())

def _ch_ena(item, dest, ctx):
    ftp = item.get("fastq_ftp")
    if not ftp:
        raise RuntimeError("no ENA fastq_ftp for %s" % item.get("run_accession"))
    urls = [u.strip() for u in ftp.split(";") if u.strip()]
    if not urls:
        raise RuntimeError("empty fastq list")
    files = []
    for u in urls:
        hu = u.replace("ftp://", "https://", 1)
        fname = u.rsplit("/", 1)[-1]
        out = Path(dest) / fname
        if out.exists() and out.stat().st_size > 0:
            files.append(str(out))
            continue
        utils.download_url(hu, out, retries=ctx.retries)
        files.append(str(out))
    if not files:
        raise RuntimeError("no files from ENA")
    return files

def _ch_sratools(item, dest, ctx):
    if not utils.which("prefetch") or not utils.which("fasterq-dump"):
        raise RuntimeError("sra-tools (prefetch/fasterq-dump) not available")
    run = item["run_accession"]
    utils.run_cmd(["prefetch", "--output-directory", str(dest), run], timeout=ctx.timeout)
    # prefetch writes into <dest>/<run>/<run>.sra (not into the sra-tools cache),
    # so fasterq-dump must be given the local file path rather than the accession.
    local = Path(dest) / run / (run + ".sra")
    if not local.exists():
        local = Path(dest) / (run + ".sra")
    if not local.exists():
        raise RuntimeError("prefetch produced no local .sra for %s" % run)
    utils.run_cmd(["fasterq-dump", "--outdir", str(dest), "--gzip",
                   "--threads", str(ctx.threads), str(local)], timeout=ctx.timeout)
    files = [str(p) for p in Path(dest).glob("%s*.fastq.gz" % run)]
    if not files:
        raise RuntimeError("sra-tools produced no fastq")
    return files

def _ch_aws(item, dest, ctx):
    run = item["run_accession"]
    url = "https://sra-pub-run-odp.s3.amazonaws.com/sra/%s/%s" % (run, run)
    out = Path(dest) / (run + ".sra")
    if not (out.exists() and out.stat().st_size > 0):
        utils.download_url(url, out, retries=ctx.retries)
    if utils.which("fasterq-dump"):
        utils.run_cmd(["fasterq-dump", "--outdir", str(dest), "--gzip", str(out)], timeout=ctx.timeout)
        files = [str(p) for p in Path(dest).glob("%s*.fastq.gz" % run)]
        if files:
            return files
    return [str(out)]

download.register(download.Channel("ena", "sra", 10, lambda: True, _ch_ena))
download.register(download.Channel("sra-tools", "sra", 20, lambda: bool(utils.which("prefetch") and utils.which("fasterq-dump")), _ch_sratools))
download.register(download.Channel("aws", "sra", 30, lambda: True, _ch_aws))

def run_sra(ctx):
    if not env.preflight(ctx, "sra"):
        raise env.PreflightError("pre-download environment check failed")
    if ctx.file:
        ids = [l.strip() for l in Path(ctx.file).read_text(encoding="utf-8").splitlines()]
    else:
        ids = [ctx.id]
    runs = resolve_id_list(ids)
    if not runs:
        return report.empty_report(ctx, "sra", 0)
    estimated = 0
    for run in runs:
        for x in (run.get("fastq_bytes") or "").split(";"):
            x = x.strip()
            if x.isdigit():
                estimated += int(x)
    free, needed, ok = env.check_disk(ctx.out, estimated, ctx.min_free)
    if estimated and not ok:
        raise env.PreflightError("insufficient disk space: need ~%s, free %s" % (utils.human_bytes(needed), utils.human_bytes(free)))
    state = utils.load_state(ctx.state_file)
    done = state.setdefault("sra", {})
    dm = download.DownloadManager("sra", ctx.channels, ctx.exclude)
    rows = []
    success = failed = skipped = 0
    total_bytes = 0
    lock = threading.Lock()
    def worker(run):
        acc = run["run_accession"]
        rec = done.get(acc, {})
        if not ctx.force and rec.get("status") == "done" and all(Path(p).exists() and Path(p).stat().st_size > 0 for p in rec.get("files", [])):
            return ("skip", acc, rec, None)
        try:
            ch, files = dm.download(run, ctx.out, ctx)
            b = sum(Path(f).stat().st_size for f in files)
            return ("ok", acc, {"status": "done", "channel": ch, "files": files, "bytes": b, "time": utils.now_iso()}, (ch, files, b))
        except Exception as e:
            return ("fail", acc, {"status": "failed", "error": str(e), "time": utils.now_iso()}, None)
    def on_done(res):
        nonlocal success, failed, skipped, total_bytes
        kind, acc, rec, payload = res
        with lock:
            if kind == "skip":
                skipped += 1
                total_bytes += rec.get("bytes", 0)
                rows.append(report.new_row(acc, "skipped", rec.get("channel"), len(rec.get("files", [])), rec.get("bytes", 0)))
            elif kind == "ok":
                success += 1
                total_bytes += payload[2]
                done[acc] = {"status": "done", "channel": payload[0], "files": payload[1], "bytes": payload[2], "time": utils.now_iso()}
                rows.append(report.new_row(acc, "success", payload[0], len(payload[1]), payload[2]))
            else:
                failed += 1
                done[acc] = rec
                rows.append(report.new_row(acc, "failed", "-", 0, 0, error=rec.get("error")))
            utils.save_state(ctx.state_file, state)
    utils.iter_concurrent(runs, worker, ctx.max_parallel, on_done)
    return report.finish_report(ctx, "sra", rows, success, failed, skipped, total_bytes)