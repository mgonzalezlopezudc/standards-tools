"""Protect the distinction between an execution, a reviewed example and a verdict."""

import csv
import hashlib
import runpy
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

BIN = Path(__file__).resolve().parents[1] / "bin"
TOOL = runpy.run_path(str(BIN / "standards-conformance"))


class ConformanceTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.standard = self.root / "standard"
        self.standard.mkdir()

    def table(self, path, *rows):
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="") as output:
            writer = csv.DictWriter(output, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    def report(self, name):
        adapter = TOOL[name]
        with mock.patch.dict(adapter.__globals__, run=mock.Mock()):
            return list(adapter(self.root, self.standard, self.root))

    def test_project_check_rejects_stale_public_evidence_without_rewriting(self):
        project = self.root / "project"
        evidence = project / "doc/project/evidence"
        standard = evidence / "standard"
        conformance = evidence / "conformance"
        self.table(standard / "itu/1/requirements/a.csv", dict(id="A"))
        self.table(conformance / "depth.csv",
                   dict(profile="AIS", scope="current", target="core", achieved="undeclared", evidence="depth.md"))
        (conformance / "depth.md").touch()
        # A small campaign exporter exercises the same subprocess boundary as CI.
        campaign = project / "doc/project/enforcement/campaign.py"
        self.table(campaign.with_suffix(".csv"),
                   dict(source="ais", id="A", clause="1", locator="a", role="ship", behavior="wait",
                        campaign_verdict="pending review", disposition="mapped", observations="",
                        related_checks="", qualification="", basis="", next_check=""))
        campaign.write_text("import shutil, sys\nfrom pathlib import Path\n"
                            "assert sys.argv[1] == '--export'\n"
                            "shutil.copyfile(Path(__file__).with_suffix('.csv'), sys.argv[2])\n")
        for command in ("standards-inventory", "standards-conformance"):
            subprocess.run([BIN / command, "project", "--write"], cwd=self.root, check=True, capture_output=True)

        def check():
            return subprocess.run([BIN / "standards-conformance", "project"], cwd=self.root,
                                  capture_output=True, text=True)

        result = check()
        self.assertEqual(result.returncode, 0, result.stderr)
        for path in (standard / "inventory.csv", standard / "index.md", conformance / "status.md"):
            with self.subTest(path=path):
                original = path.read_bytes()
                path.write_bytes(b"stale")
                result = check()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(f"Stale {path}", result.stderr)
                self.assertEqual(path.read_bytes(), b"stale")
                path.write_bytes(original)
        campaign.write_text("raise SystemExit('campaign rejected')\n")
        result = check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("campaign rejected", result.stderr)

    def test_miot_two_editions_and_one_stale_example(self):
        quality = self.root / "tests/quality"
        archive = self.root / "tests/reports/black-box"
        row = dict(catalog="rpl", requirement="R1", catalog_locator="RFC 1 and RFC 2",
                   topic="case", scope="example", examples="a b", related="", basis="scope")
        self.table(quality / "requirements.csv", row)
        self.table(quality / "claims.csv", dict(id="a", file="a.test"), dict(id="b", file="b.test"))
        for edition in ("rfc1", "rfc2"):
            self.table(self.standard / "rfc" / edition / "requirements.csv", row)
        for name in ("a.test", "b.test"):
            (self.root / name).write_bytes(b"fixture")
        digest = hashlib.sha256(b"fixture").hexdigest()
        self.table(archive / "60/native.csv",
                   dict(file="a.test", sha256=digest, debug="PASS", release="PASS"),
                   dict(file="b.test", sha256=digest, debug="PASS", release="PASS"))
        (archive / "57").mkdir()
        for filename in ("60/inputs.sha256", "60/checks.csv", "57/checks.csv", "57/inventory.csv"):
            (archive / filename).touch()
        entry, = self.report("miot")
        self.assertEqual(entry["editions"], "rfc/rfc1 rfc/rfc2")
        self.assertEqual((entry["execution"], entry["verdict"]), ("recorded", "unassessed"))
        (self.root / "b.test").write_text("changed")
        entry, = self.report("miot")
        self.assertEqual(entry["execution"], "some")
        self.assertNotIn("b.test", entry["run_records"])

    def test_miot_paired_results_stay_with_their_snapshot(self):
        archive = self.root / "tests/reports/black-box"
        for name in ("57/inventory.csv", "57/checks.csv", "60/inputs.sha256", "60/checks.csv"):
            (archive / name).parent.mkdir(parents=True, exist_ok=True)
            (archive / name).touch()
        fixture = self.root / "a.test"
        fixture.write_bytes(b"fixture")
        digest = hashlib.sha256(fixture.read_bytes()).hexdigest()
        debug = dict(file=fixture.name, sha256=digest, mode="debug", result="PASS", revision="first")
        release = dict(debug, mode="release", result="FAIL")
        path = archive / "62/checks.csv"
        self.table(path, debug, dict(release, revision="second"), dict(release, sha256="stale"))
        self.table(archive / "62/scripts.csv", release)
        self.table(archive / "63/checks.csv", release)
        self.assertFalse(TOOL["miot_runs"](self.root))

        self.table(path, debug, release)
        self.assertEqual(TOOL["miot_runs"](self.root)[fixture.name],
                         ["62 checks at first debug PASS release FAIL"])
        self.table(path, debug, debug)
        with self.assertRaisesRegex(ValueError, "repeated mode"):
            TOOL["miot_runs"](self.root)

        for outcome in ("", "SKIP"):
            self.table(path, dict(debug, result=outcome), release)
            self.assertFalse(TOOL["miot_runs"](self.root))
        self.table(archive / "66/checks.csv", *(
            dict(file=fixture.name, sha256=digest, mode=mode, result="PASS")
            for mode in ("release", "debug")))
        self.table(archive / "67/native.csv",
                   dict(file=fixture.name, sha256=digest, debug="FAIL", release="PASS"))
        self.assertEqual(TOOL["miot_runs"](self.root)[fixture.name],
                         ["66 checks debug PASS release PASS", "67 native debug FAIL release PASS"])
        fixture.write_bytes(b"other")
        self.assertFalse(TOOL["miot_runs"](self.root))

    def test_miot_offline_capture_requires_both_sources_and_matching_cases(self):
        archive = self.root / "tests/reports/black-box"
        for name in ("57/inventory.csv", "57/checks.csv", "60/inputs.sha256", "60/checks.csv"):
            (archive / name).parent.mkdir(parents=True, exist_ok=True)
            (archive / name).touch()
        review = archive / "61"
        self.table(review / "claims.csv", dict(id="c", file="check.py"))
        self.table(review / "peers.csv", dict(method="offline", harness="check.py", file="a.test"))
        for name in ("check.py", "a.test"):
            (self.root / name).write_text(name)
        debug = dict(claim="c", mode="debug", result="PASS", revision="first", scenario="1",
                     raw="True", seed_set="0", decoder="decoder", capture_sha256="capture",
                     checker_sha256=hashlib.sha256(b"check.py").hexdigest(),
                     fixture_sha256=hashlib.sha256(b"a.test").hexdigest())
        release = dict(debug, mode="release")
        self.table(review / "sender.csv", debug, dict(release, scenario="2"),
                   dict(release, capture_sha256="other"))
        self.assertFalse(TOOL["miot_runs"](self.root))
        self.table(review / "sender.csv", debug, release)
        runs = TOOL["miot_runs"](self.root)
        self.assertEqual(list(runs), ["check.py"])
        self.assertIn("offline decoder c scenario=1", runs["check.py"][0])
        for name in ("check.py", "a.test"):
            (self.root / name).write_text("stale")
            self.assertFalse(TOOL["miot_runs"](self.root))
            (self.root / name).write_text(name)

    def test_rodas_same_locator_different_roles_and_missing_source(self):
        self.table(self.standard / "bindings.csv", dict(reference="Spec", editions="example/1"))
        row = dict(profile="A", edition="Spec", locator="1", role="sender",
                   obligation="reserved bits", status="partial", claims="c1", limit="scope", execution="run")
        self.table(self.root / "assessments.csv", row, dict(row, role="receiver"))
        self.table(self.root / "history.csv", row, row)
        rows = self.report("rodas")
        self.assertEqual([r["execution"] for r in rows], ["recorded", "unlinked"])
        self.table(self.standard / "missing-sources.csv",
                   dict(edition="example/1", publisher="https://example.org", review="Check clause 1."))
        for r in rows:
            r["sources"] = TOOL["source_status"](self.standard, r["editions"].split())
        self.assertIn("| 2 |", "\n".join(TOOL["gaps"](self.standard, rows)))
        (self.standard / "example/1").mkdir(parents=True)
        (self.standard / "example/1/sources.csv").touch()
        with self.assertRaisesRegex(ValueError, "missing-sources"):
            TOOL["gaps"](self.standard, rows)

    def test_ardora_related_check_does_not_count_as_run(self):
        self.table(self.standard / "itu/1/requirements/a.csv", dict(id="A"))
        self.table(self.root / "decisions.csv",
                   dict(source="ais", id="A", clause="1", locator="a", role="ship", behavior="wait",
                        campaign_verdict="pending review", disposition="mapped", observations="",
                        related_checks="CH1", qualification="", basis="", next_check=""))
        entry, = self.report("ardora")
        self.assertEqual((entry["evidence"], entry["execution"], entry["verdict"]),
                         ("related", "unlinked", "unassessed"))

    def test_depth_keeps_target_separate_and_requires_evidence(self):
        row = dict(profile="A", scope="prior build", target="dynamics", achieved="core", evidence="runs.md")
        self.table(self.root / "depth.csv", row)
        with self.assertRaisesRegex(ValueError, "depth record"):
            TOOL["depths"](self.root)
        (self.root / "runs.md").touch()
        self.assertIn("| dynamics | core |", TOOL["depths"](self.root)[-1])
        self.table(self.root / "depth.csv", dict(row, achieved="PASS"))
        with self.assertRaisesRegex(ValueError, "depth record"):
            TOOL["depths"](self.root)
