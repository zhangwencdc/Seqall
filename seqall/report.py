"""Work-report generation (Markdown + JSON) and shared row helpers."""
import json
import logging
from datetime import datetime
from pathlib import Path

from . import utils

LOG = logging.getLogger("seqall")


def new_row(id, status, channel, nfiles, bytes_, error=None):
    return {
        "id": id,
        "status": status,
        "channel": channel,
        "files": nfiles,
        "bytes": bytes_,
        "error": error,
        "time": utils.now_iso(),
    }


def finish_report(ctx, kind, rows, success, failed, skipped, total_bytes):
    """Write JSON + Markdown reports and print a summary. Returns the report dict."""
    out = Path(ctx.out)
    out.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    report = {
        "tool": "seqall",
        "kind": kind,
        "command": getattr(ctx, "command", ""),
        "timestamp": ts,
        "summary": {
            "planned": len(rows),
            "success": success,
            "failed": failed,
            "skipped": skipped,
            "total_bytes": total_bytes,
            "total_human": utils.human_bytes(total_bytes),
        },
        "items": rows,
    }
    json_path = out / ("seqall_report_%s_%s.json" % (kind, ts))
    md_path = out / ("seqall_report_%s_%s.md" % (kind, ts))
    payload = json.dumps(report, indent=2, ensure_ascii=False)
    json_path.write_text(payload, encoding="utf-8")
    md_path.write_text(_markdown(report), encoding="utf-8")
    (out / "seqall_report_latest.json").write_text(payload, encoding="utf-8")
    LOG.info("Report written: %s", md_path)
    print(_markdown(report))
    return report


def _markdown(report):
    s = report["summary"]
    lines = []
    lines.append("# Seqall %s report" % report["kind"])
    lines.append("")
    lines.append("- **Timestamp:** %s" % report["timestamp"])
    lines.append("- **Command:** `%s`" % report["command"])
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append("| Metric | Value |")
    lines.append("| --- | --- |")
    lines.append("| Planned | %d |" % s["planned"])
    lines.append("| Success | %d |" % s["success"])
    lines.append("| Failed | %d |" % s["failed"])
    lines.append("| Skipped (already done) | %d |" % s["skipped"])
    lines.append("| Total downloaded | %s |" % s["total_human"])
    lines.append("")
    lines.append("## Items")
    lines.append("")
    lines.append("| ID | Status | Channel | Files | Size | Error |")
    lines.append("| --- | --- | --- | --- | --- | --- |")
    for it in report["items"]:
        err = (it.get("error") or "").replace("\n", " ")[:80]
        lines.append("| %s | %s | %s | %s | %s | %s |" % (
            it["id"], it["status"], it["channel"], it["files"],
            utils.human_bytes(it["bytes"]), err))
    lines.append("")
    return "\n".join(lines)


def empty_report(ctx, kind, items_count):
    LOG.warning("No items resolved for %s", kind)
    return finish_report(ctx, kind, [], 0, 0, 0, 0)
