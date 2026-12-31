"""Public inventory checks run without a private standards archive."""

import csv
import json
import runpy
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TOOL = Path(__file__).resolve().parents[1] / "bin/standards-inventory"


class InventoryTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.project = Path(directory.name)
        self.root = self.project / "doc/project/evidence/standard"
        self.edition = self.root / "rfc/rfc1234"
        self.edition.mkdir(parents=True)
        self.pin = self.edition / "sources.csv"
        self.pin.write_text("document_id,source,manifest,source_sha256,pages\n"
                            "rfc1234,source/ietf/rfc1234.txt,processed/ietf/corpus.json,"
                            + "0" * 64 + ",all\n")

    def check_cli(self, *args, failure=None):
        result = subprocess.run([TOOL, self.project, *args], capture_output=True, text=True)
        if failure is None:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(failure, result.stderr)

    def test_split_register_and_stale_index(self):
        parts = self.edition / "requirements"
        parts.mkdir()
        (parts / "a.csv").write_text('id,locator\n1,"2, 3"\n')
        (parts / "b.csv").write_text("id,locator\n2,4\n")
        self.check_cli("--write")
        self.check_cli()
        with (self.root / "inventory.csv").open() as stream:
            row, = csv.DictReader(stream)
        self.assertEqual((row["path"], row["rows"]), ("rfc/rfc1234", "2"))
        (parts / "a.csv").unlink()
        self.check_cli(failure="Stale")
        (self.edition / "requirements.csv").write_text("id,locator\n2,4\n")
        self.check_cli("--write", failure="use one requirements file")

    def test_duplicate_and_invalid_pins(self):
        original = self.pin.read_text()
        self.pin.write_text(original + original.splitlines(True)[1])
        self.check_cli("--write", failure="duplicate archive document")
        self.pin.write_text(original.replace("source/ietf/", "../ietf/"))
        self.check_cli("--write", failure="invalid source pin")
        self.pin.write_text(original.replace("all", "6-4"))
        self.check_cli("--write", failure="Invalid page range")

    def test_archive_mismatch_prevents_write(self):
        inventory = runpy.run_path(str(TOOL))["inventory"]
        wrong = {("rfc1234", "source/ietf/rfc1234.txt", "processed/ietf/corpus.json", "1" * 64, "all")}
        with mock.patch.dict(inventory.__globals__, archive_pins=lambda archive: (wrong, set())):
            with self.assertRaisesRegex(ValueError, "Archive differs"):
                inventory(self.root, self.project, True, None)
        self.assertFalse((self.root / "inventory.csv").exists())

    def test_location_export_omits_source_text(self):
        export = runpy.run_path(str(TOOL))["locations"]
        folder = self.project / "processed/ietf/structure/rfc1234"
        folder.mkdir(parents=True)
        node = dict(label="1", parent_id=None, title="Private", text="Private",
                    source_spans=[dict(pdf_page_start=2, pdf_page_end=3)])
        (folder / "nodes.jsonl").write_text("".join(
            json.dumps(dict(node, kind=kind)) + "\n" for kind in ("clause", "table", "page")))
        target = self.project / "out"
        export(self.project, target, {"rfc/rfc1234": [("rfc1234", "", "processed/ietf/corpus.json", "", "all")]})
        for name, kind in [("sections", "clause"), ("objects", "table")]:
            data = (target / f"rfc/rfc1234/{name}.csv").read_text()
            self.assertIn(f",{kind},1,,2,3", data)
            self.assertNotIn("Private", data)
            self.assertNotIn(",page,", data)
