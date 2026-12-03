"""Fetch original sample metadata by BioSample / BioProject / run / assembly id.

Combines:
  * ENA read_run records (collection date, geo location, broker/center,
    first public date, library info, read counts) and
  * ENA Biosample attributes (sample type, host, isolation source, and any
    resistance / AMR related attributes present in the submission) plus
  * NCBI E-utilities as a fallback for ids that are not mirrored on ENA.

Output formats: json (default), csv, text.
"""
import csv
import json
import logging
import urllib.parse
import urllib.request
from pathlib import Path

from . import sra, utils

LOG = logging.getLogger("seqall")


def _ena_biosample(idv, timeout=30):
    url = "https://www.ebi.ac.uk/ena/portal/api/search?result=biosample&query=" + \
          urllib.parse.quote("accession=%s" % idv) + \
          "&format=json"
    req = urllib.request.Request(url, headers={"User-Agent": "seqall/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read().decode("utf-8")
        return json.loads(data) if data.strip() else []
    except Exception:  # noqa
        return []


def _ncbi_esummary(db, idv, timeout=30):
    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=%s&term=%s&retmode=json" % (
        db, urllib.parse.quote(idv))
    try:
        ids = utils.http_get_json(url).get("esearchresult", {}).get("idlist", [])
        if not ids:
            return {}
        s = utils.http_get_json(
            "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=%s&id=%s&retmode=json"
            % (db, ids[0]))
        return s.get("result", {}).get(ids[0], {})
    except Exception as e:  # noqa
        LOG.warning("NCBI esummary failed for %s: %s", idv, e)
        return {}


def fetch_one(idv):
    rec = {"query": idv.strip()}
    try:
        runs = sra.resolve_runs(idv)
        if runs:
            rec["sra"] = runs
    except Exception as e:  # noqa
        LOG.warning("ENA read_run lookup failed for %s: %s", idv, e)
    bs = _ena_biosample(idv)
    if bs:
        rec["biosample"] = bs
    if not bs:
        for db in ("biosample", "assembly", "bioproject"):
            n = _ncbi_esummary(db, idv)
            if n:
                rec.setdefault("ncbi", {})[db] = n
                break
    return rec


def flatten(rec):
    flat = {"query": rec.get("query")}
    for run in rec.get("sra", []):
        flat.setdefault("run_accession", run.get("run_accession"))
        flat.setdefault("study_accession", run.get("study_accession"))
        flat.setdefault("sample_accession", run.get("sample_accession"))
        flat.setdefault("secondary_sample_accession", run.get("secondary_sample_accession"))
        for k in ("collection_date", "location", "broker_name", "center_name",
                  "first_public", "last_updated", "instrument_platform", "library_strategy",
                  "library_source", "library_layout", "scientific_name", "tax_id",
                  "base_count", "read_count"):
            flat.setdefault(k, run.get(k))
    if rec.get("biosample"):
        for attr in rec["biosample"][0].get("attributes", []):
            tag = attr.get("tag", "").strip().lower().replace(" ", "_")
            if tag:
                flat.setdefault("bs_" + tag, attr.get("value"))
    if rec.get("ncbi"):
        for db, n in rec["ncbi"].items():
            for k in ("organism", "title", "summary", "modificationdate", "species"):
                if k in n:
                    flat.setdefault("ncbi_%s_%s" % (db, k), n.get(k))
    return flat


def run_metadata(ctx):
    if ctx.file:
        ids = [l.strip() for l in Path(ctx.file).read_text(encoding="utf-8").splitlines()
               if l.strip() and not l.startswith("#")]
    else:
        ids = [ctx.id]
    records = [fetch_one(i) for i in ids]
    out = Path(ctx.out)
    out.mkdir(parents=True, exist_ok=True)
    if ctx.format == "json":
        path = out / "seqall_metadata.json"
        path.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    elif ctx.format == "csv":
        path = out / "seqall_metadata.csv"
        flats = [flatten(r) for r in records]
        cols = sorted({k for f in flats for k in f})
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            for f in flats:
                w.writerow(f)
    else:  # text
        path = out / "seqall_metadata.txt"
        lines = []
        for r in records:
            lines.append("=== %s ===" % r.get("query"))
            flat = flatten(r)
            for k in sorted(flat):
                lines.append("  %s: %s" % (k, flat[k]))
            lines.append("")
        path.write_text("\n".join(lines), encoding="utf-8")
    LOG.info("Metadata written: %s", path)
    print("Metadata written: %s" % path)
    return records