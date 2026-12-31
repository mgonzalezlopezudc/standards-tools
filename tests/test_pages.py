"""Page search must preserve source identity and the independent clause indexes."""

import json
import runpy
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

runpy.run_path(str(Path(__file__).resolve().parents[1] / "bin/standards-pages"))
import archive_pages as pages


class PageSearchTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "source/ietf/example.txt"
        self.source.parent.mkdir(parents=True)
        self.parts = ["Preamble — 2 and 4 and 6", "", "2.4.6 Transport"]
        self.source.write_text("\f".join(self.parts), encoding="utf-8")
        self.directory = self.root / "processed/ietf"
        self.text = self.directory / "documents/example/text.txt"
        self.files = self.text.parent / "pages"
        self.files.mkdir(parents=True)
        self.text.write_bytes(self.source.read_bytes())
        for number, body in enumerate(self.parts, 1):
            (self.files / f"page-{number:06d}.txt").write_text(body, encoding="utf-8")
        digest = pages.digest(self.text.read_bytes())
        self.entry = dict(document_id="example", source_path=str(self.source), source_sha256=digest,
                          extracted_pdf_pages=None, pdf_page_count=3)
        self.manifest = dict(documents=[self.entry], artifact_sha256={"documents/example/text.txt": digest})
        (self.directory / "corpus.json").write_text(json.dumps(self.manifest))
        self.path = self.root / "processed/pages.sqlite"
        self.docs = pages.documents(self.root)
        pages.publish(self.root, self.docs, self.path)

    def matches(self, query):
        with closing(sqlite3.connect(self.path)) as db:
            return list(pages.lookup(db, self.root, self.docs, query, "example", 10))

    def test_preamble_blank_page_unicode_offsets_and_adjacent_numbers(self):
        pages.check_pages(self.root)
        self.assertEqual(self.matches("Preamble")[0]["page"], 1)
        result, = self.matches("2.4.6")
        self.assertEqual(result["page"], 3)
        _, offsets = result["locator"].split("@")
        start, stop = map(int, offsets.split(":"))
        self.assertEqual(self.text.read_text(encoding="utf-8")[start:stop], self.parts[2])

    def test_scope_and_duplicates(self):
        subset = self.directory / "subset"
        subset.mkdir()
        extra = subset / "corpus.json"
        extra.write_text(json.dumps(self.manifest))
        with self.assertRaisesRegex(ValueError, "Duplicate full document"):
            pages.documents(self.root)
        self.entry["extracted_pdf_pages"] = [3]
        extra.write_text(json.dumps(self.manifest))
        self.assertEqual(pages.documents(self.root), self.docs)
        (self.directory / "corpus.json").unlink()
        with self.assertRaisesRegex(ValueError, "source files differ"):
            pages.documents(self.root)

    def test_stale_source_even_on_miss(self):
        self.source.write_text("New term")
        with self.assertRaisesRegex(ValueError, "Changed source"):
            self.matches("New")

    def test_failed_publication_keeps_previous_database(self):
        snapshot = self.path.read_bytes()
        (self.files / "page-000003.txt").write_text("Altered page")
        with self.assertRaisesRegex(ValueError, "Page 3"):
            pages.publish(self.root, self.docs, self.path)
        self.assertEqual(self.path.read_bytes(), snapshot)

    def test_wrong_offsets_are_detected(self):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("UPDATE pages SET start=5 WHERE page=1")
            db.commit()
        with self.assertRaisesRegex(ValueError, "mapping differs"):
            pages.check_pages(self.root)
