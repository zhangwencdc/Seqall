"""Offline smoke tests for Seqall (no network required)."""
import argparse
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from seqall import download, metadata, report, sra, utils
import seqall.genome  # noqa: F401  (registers genome channels)


class TestCli(unittest.TestCase):
    def test_help_and_version(self):
        for args in (["--help"], ["--version"]):
            proc = subprocess.run(
                [sys.executable, "-m", "seqall"] + args,
                capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(proc.stdout.strip())


class TestUtils(unittest.TestCase):
    def test_parse_size(self):
        self.assertEqual(utils.parse_size("1G"), 1024 ** 3)
        self.assertEqual(utils.parse_size("500M"), 500 * 1024 ** 2)
        self.assertEqual(utils.parse_size("1024"), 1024)
        self.assertIsNone(utils.parse_size("abc"))

    def test_human_bytes(self):
        self.assertEqual(utils.human_bytes(1024), "1.00 KB")
        self.assertEqual(utils.human_bytes(None), "NA")

    def test_state_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "state.json"
            utils.save_state(p, {"genome": {"x": 1}})
            self.assertEqual(utils.load_state(p), {"genome": {"x": 1}})


class TestChannels(unittest.TestCase):
    def test_registered(self):
        self.assertIn("ncbi-https", download.list_channels("genome"))
        self.assertIn("datasets", download.list_channels("genome"))
        for name in ("ena", "sra-tools", "aws"):
            self.assertIn(name, download.list_channels("sra"))

    def test_priority(self):
        channels = download.get_channels("genome", preferred=["datasets", "ncbi-https"])
        names = [c.name for c in channels]
        self.assertIn("ncbi-https", names)
        if "datasets" in names:  # datasets CLI is optional
            self.assertEqual(names[0], "datasets")

    def test_query_detection(self):
        self.assertEqual(sra.detect_query_field("SRR000001"), "run_accession=SRR000001")
        self.assertEqual(sra.detect_query_field("PRJNA123"), "secondary_study_accession=PRJNA123")


class TestReport(unittest.TestCase):
    def test_finish_report(self):
        with tempfile.TemporaryDirectory() as d:
            ctx = argparse.Namespace(out=d, command="test")
            report.finish_report(ctx, "genome", [], 0, 0, 0, 0)
            files = sorted(p.name for p in Path(d).glob("seqall_report*"))
            self.assertTrue(any(f.endswith(".md") for f in files))
            self.assertTrue(any(f.endswith(".json") for f in files))
            self.assertIn("seqall_report_latest.json", files)


class TestMetadata(unittest.TestCase):
    def test_flatten(self):
        rec = {
            "query": "SRR1",
            "sra": [{"run_accession": "SRR1", "collection_date": "2020-01-01"}],
            "biosample": [{"attributes": [{"tag": "host", "value": "Human"}]}],
        }
        flat = metadata.flatten(rec)
        self.assertEqual(flat["run_accession"], "SRR1")
        self.assertEqual(flat["bs_host"], "Human")


if __name__ == "__main__":
    unittest.main()
