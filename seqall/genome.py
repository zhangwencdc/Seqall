"""Genome download from NCBI by species / genus / taxon id."""
import json
import logging
import threading
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

from . import download, env, report, utils

LOG = logging.getLogger("seqall")

FTP_SUFFIX = {
    "genome": "_genomic.fna.gz",
    "protein": "_protein.faa.gz",
    "cds": "_cds_from_genomic.fna.gz",
    "rna": "_rna_from_genomic.fna.gz",
    "gff": "_genomic.gff.gz",
    "gtf": "_genomic.gtf.gz",
}
DATASETS_INCLUDE = {
    "genome": "genome",
    "protein": "protein",
    "cds": "cds",
    "rna": "rna",
    "gff": "gff3",
    "gtf": "gtf",
}

def _eutils(url):
    req = urllib.request.Request(url, headers={"User-Agent": "seqall/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))

def resolve_assemblies(taxon, level="complete", refseq_only=False, limit=500):
    if str(taxon).isdigit():
        term = "txid%s[Organism]" % taxon
    else:
        term = '"%s"[Organism]' % taxon
    base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    search = base + "esearch.fcgi?db=assembly&term=" + urllib.parse.quote(term) + "&retmax=%d&retmode=json" % limit
    ids = _eutils(search).get("esearchresult", {}).get("idlist", [])
    if not ids:
        return []
    summ = _eutils(base + "esummary.fcgi?db=assembly&id=" + ",".join(ids) + "&retmode=json")
    result = summ.get("result", {})
    items = []
    for uid in ids:
        d = result.get(uid)
        if not d:
            continue
        status = d.get("assemblystatus") or ""
        if level and level != "all" and level.lower() not in status.lower():
            continue
        if refseq_only and not d.get("refseq"):
            continue
        ftp = d.get("ftppath_genbank") or d.get("ftppath_refseq")
        if not ftp:
            continue
        items.append({
            "acc": d.get("assemblyaccession"),
            "ftp": ftp.rstrip("/"),
            "name": d.get("speciesname", taxon),
            "level": status,
            "refseq": bool(d.get("refseq")),
        })
    LOG.info("Resolved %d assemblies for %s (level=%s)", len(items), taxon, level)
    return items

def _ch_datasets(item, dest, ctx):
    if not utils.which("datasets"):
        raise RuntimeError("datasets CLI not found")
    includes = [DATASETS_INCLUDE[f] for f in ctx.formats if f in DATASETS_INCLUDE]
    if not includes:
        includes = ["genome"]
    acc = item["acc"]
    zipf = Path(dest) / (acc + ".zip")
    if not zipf.exists():
        utils.run_cmd(["datasets", "download", "genome", "accession", acc, "--include", ",".join(includes), "--filename", str(zipf)], timeout=ctx.timeout)
    with zipfile.ZipFile(zipf) as z:
        z.extractall(dest)
    files = [str(p) for p in Path(dest).rglob("%s*" % acc) if p.is_file()]
    if not files:
        raise RuntimeError("datasets extracted nothing")
    return files

def _ch_https(item, dest, ctx):
    base = item["ftp"].rstrip("/")
    # NCBI exposes the same FTP tree over HTTPS; prefer it because plain FTP
    # is blocked on many networks and README promises HTTPS downloads.
    if base.startswith("ftp://"):
        base = "https://" + base[len("ftp://"):]
    dname = base.rsplit("/", 1)[-1]
    prefix = dname
    files = []
    for f in ctx.formats:
        suf = FTP_SUFFIX.get(f)
        if not suf:
            LOG.warning("unknown format %s, skipping", f)
            continue
        fname = prefix + suf
        url = base + "/" + fname
        out = Path(dest) / fname
        if out.exists() and out.stat().st_size > 0:
            files.append(str(out))
            continue
        utils.download_url(url, out, retries=ctx.retries)
        files.append(str(out))
    if not files:
        raise RuntimeError("no files downloaded via https")
    return files

download.register(download.Channel(
    "ncbi-https", "genome", 10, lambda: True, _ch_https))
download.register(download.Channel(
    "datasets", "genome", 20, lambda: bool(utils.which("datasets")), _ch_datasets))

def run_genome(ctx):
    if not env.preflight(ctx, "genome"):
        raise env.PreflightError("pre-download environment check failed")
    taxa = [t.strip() for t in ctx.taxon.split(",") if t.strip()]
    items = []
    for t in taxa:
        items.extend(resolve_assemblies(t, ctx.level, ctx.refseq, ctx.limit))
    seen = set()
    uniq = []
    for it in items:
        if it["acc"] in seen:
            continue
        seen.add(it["acc"])
        uniq.append(it)
    items = uniq
    if not items:
        return report.empty_report(ctx, "genome", 0)
    state = utils.load_state(ctx.state_file)
    done = state.setdefault("genome", {})
    dm = download.DownloadManager("genome", ctx.channels, ctx.exclude)
    rows = []
    success = failed = skipped = 0
    total_bytes = 0
    lock = threading.Lock()
    def worker(it):
        acc = it["acc"]
        rec = done.get(acc, {})
        if not ctx.force and rec.get("status") == "done" and all(Path(p).exists() and Path(p).stat().st_size > 0 for p in rec.get("files", [])):
            return ("skip", acc, rec, None)
        try:
            ch, files = dm.download(it, ctx.out, ctx)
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
    utils.iter_concurrent(items, worker, ctx.max_parallel, on_done)
    return report.finish_report(ctx, "genome", rows, success, failed, skipped, total_bytes)