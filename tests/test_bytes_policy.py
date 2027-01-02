"""Byte policy regressions use disposable Git repositories, never normalize fixtures."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location("check_bytes", Path(__file__).resolve().parents[1] / "scripts/check_bytes.py")
policy = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(policy)


class BytesPolicyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        subprocess.run(["git", "init", "-q", str(self.root)], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(self.root), "config", "core.autocrlf", "false"], check=True)

    def write(self, name, raw, track=True):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(raw)
        if track:
            subprocess.run(["git", "-C", str(self.root), "add", "--", name], check=True, capture_output=True)
        return p

    def test_tracked_source_rejects_bom_crlf_and_invalid_utf8_without_writing(self):
        for name, raw in (("scripts/a.py", b"\xef\xbb\xbfpass\r\n"), ("docs/a.md", b"\xff\n")):
            self.write(name, raw)
        errors, count = policy.check(self.root, policy.tracked_names(self.root))
        self.assertEqual(count, 2)
        self.assertTrue(any("BOM" in x for x in errors))
        self.assertTrue(any("CR/CRLF" in x for x in errors))
        self.assertTrue(any("invalid UTF-8" in x for x in errors))
        self.assertEqual((self.root / "scripts/a.py").read_bytes(), b"\xef\xbb\xbfpass\r\n")

    def test_untracked_and_ignored_files_are_excluded_by_default(self):
        self.write("scripts/good.py", b"pass\n")
        self.write("scripts/untracked.py", b"bad\r\n", track=False)
        self.write(".gitignore", b"ignored/\n")
        self.write("ignored/bad.py", b"bad\r\n", track=False)
        self.assertEqual(policy.check(self.root, policy.tracked_names(self.root))[0], [])
        names = policy.tracked_names(self.root, include_untracked=True)
        self.assertIn("scripts/untracked.py", names)
        self.assertNotIn("ignored/bad.py", names)
        self.assertTrue(policy.check(self.root, names)[0])

    def test_frozen_contracts_cases_and_historical_json_keep_exact_bytes(self):
        names = ["examples/contracts/a.json", "examples/baseline.json", "cases/a/manifest.json", ".workbench/tasks/TASK-CARD.md", "src/vendor/a.py", "tests/frozen/a.json"]
        for name in names:
            self.write(name, b"\xef\xbb\xbflegacy\r\n")
        self.assertEqual(policy.check(self.root, policy.tracked_names(self.root)), ([], 0))
        for name in names:
            self.assertEqual((self.root / name).read_bytes(), b"\xef\xbb\xbflegacy\r\n")

    def test_case_collisions_include_directories_and_frozen_inputs(self):
        errors = policy.path_errors(["src/Tools/a.py", "src/tools/b.py", "cases/A.zip", "cases/a.zip"])
        self.assertTrue(any("src/tools" in e for e in errors))
        self.assertTrue(any("cases/a.zip" in e for e in errors))
        self.assertTrue(policy.path_errors(["docs/CON.md", "docs/end.", "docs/x:y.md"]))

    def test_locks_python_version_and_hidden_templates_are_candidates(self):
        for name in (".python-version", "requirements-build.lock", "requirements-dev.lock", "requirements-security.lock", "src/canonrig/_templates/base/.gitignore", "src/canonrig/_templates/base/.editorconfig"):
            self.assertTrue(policy.is_candidate(name), name)
        self.write("requirements-dev.lock", b"hash-locked\r\n", track=False)
        self.assertIn("requirements-dev.lock", policy.archive_names(self.root))
        self.assertTrue(policy.check(self.root, ["requirements-dev.lock"])[0])

    def test_manifest_rejects_escape_and_accepts_standard_rows(self):
        p = self.root / "SHA256SUMS.txt"
        p.write_text("0" * 64 + "  scripts/a.py\n", encoding="utf-8")
        self.assertEqual(policy.manifest_names(p), ["scripts/a.py"])
        for name in ("../escape.py", "/absolute.py", "C:/escape.py", "src\\bad.py"):
            p.write_text("0" * 64 + "  " + name + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                policy.manifest_names(p)

    def test_archive_fallback_only_reads_controlled_source_roots(self):
        self.write("scripts/a.py", b"pass\n", track=False)
        self.write("artifacts/bad.py", b"bad\r\n", track=False)
        self.write(".venv/bad.py", b"bad\r\n", track=False)
        self.assertEqual(policy.archive_names(self.root), ["scripts/a.py"])
        self.assertEqual(policy.check(self.root, policy.archive_names(self.root)), ([], 1))


if __name__ == "__main__":
    unittest.main()
