"""Offline scaffold contracts; opt in to network/wheel/fresh acceptance explicitly."""
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from canonrig.cli import main
from canonrig.engineering import REQUIRED, check, init, project_names


class EngineeringScaffoldTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="canonrig-engineering-test-")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.root = self.base / "project"

    def scaffold(self, name="example-project"):
        return init(self.root, name)

    def test_default_scaffold_smoke(self):
        result = self.scaffold()
        self.assertEqual(result["package"], "example_project")
        self.assertEqual(check(self.root)["errors"], [])
        self.assertTrue(check(self.root)["warnings"])
        self.assertFalse((self.root / "LICENSE").exists())
        self.assertIn("YEAR COPYRIGHT_HOLDER", (self.root / "LICENSE.example").read_text())
        for path in self.root.rglob("*"):
            if path.is_file():
                content = path.read_bytes()
                self.assertNotIn(b"@@", content, path)
                self.assertNotIn(b"\r", content, path)

    def test_name_mapping_and_rejection(self):
        for name, expected in (("My_Tool", ("my-tool", "my_tool")),
                               ("class", ("class", "project_class")),
                               ("json", ("json", "project_json"))):
            self.assertEqual(project_names(name), expected)
        for name in ("", "../bad", "a/b", "a\\b", "-bad", "a..b", "a--b", "a ", "nul", "COM1", "x\n", "a" * 65, "中文"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                project_names(name)
        self.scaffold("class")
        self.assertTrue((self.root / "src/project_class/cli.py").is_file())
        self.assertEqual(check(self.root)["status"], "PASS")

    def test_existing_destination_is_untouched(self):
        self.root.mkdir()
        sentinel = self.root / "keep"
        sentinel.write_bytes(b"user data")
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.scaffold()
        self.assertEqual(sentinel.read_bytes(), b"user data")

    def test_unsafe_destinations(self):
        for name in (".", "..", "CON", "target.", "bad:name", "folder/../project"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                init(self.base / name)
        with self.assertRaisesRegex(ValueError, "parent"):
            init(self.base / "missing" / "project")

    def test_symlinks_are_refused(self):
        real = self.base / "real"
        real.mkdir()
        link = self.base / "link"
        try:
            link.symlink_to(real, target_is_directory=True)
        except OSError:
            self.skipTest("symlink creation unavailable on this host")
        with self.assertRaisesRegex(ValueError, "symlink|reparse"):
            init(link / "project")
        self.scaffold()
        file = self.root / "README.md"
        file.unlink()
        file.symlink_to(real / "missing")
        self.assertEqual(check(self.root)["status"], "FAIL")

    def test_atomic_failure_cleans_staging(self):
        with mock.patch("canonrig.engineering._publish", side_effect=OSError("rename failed")):
            with self.assertRaisesRegex(OSError, "rename failed"):
                self.scaffold()
        self.assertFalse(self.root.exists())
        self.assertEqual(list(self.base.iterdir()), [])

    def test_publish_race_does_not_replace_new_empty_destination(self):
        from canonrig.engineering import _publish
        staging = self.base / "staging"
        staging.mkdir()
        (staging / "file").write_bytes(b"new")
        self.root.mkdir()
        with self.assertRaises(OSError):
            _publish(staging, self.root)
        self.assertEqual(list(self.root.iterdir()), [])
        self.assertEqual((staging / "file").read_bytes(), b"new")

    def test_verify_text_contract(self):
        import runpy
        self.scaffold()
        check_text = runpy.run_path(str(self.root / "scripts/engineering.py"))["check_text"]
        check_text()
        path = self.root / "README.md"
        for malformed in (b"line\r\n", b"\xef\xbb\xbfline\n", b"no newline", b"\xff\n"):
            path.write_bytes(malformed)
            with self.subTest(content=malformed), self.assertRaises((ValueError, UnicodeError)):
                check_text()

    def test_each_required_file_missing_fails(self):
        self.scaffold()
        for relative in REQUIRED:
            path = self.root / relative
            original = path.read_bytes()
            path.unlink()
            with self.subTest(file=relative):
                result = check(self.root)
                self.assertEqual(result["status"], "FAIL")
                self.assertTrue(any(relative in error for error in result["errors"]), result)
            path.write_bytes(original)

    def test_bad_version_lock_and_package_fail(self):
        self.scaffold()
        for relative, content, expected in (
            (".python-version", b"3.12.0\n", ".python-version"),
            ("requirements-build.lock", b"setuptools>=1\nwheel==0.45.1\n", "hash"),
            ("pyproject.toml", b"invalid [", ""),
        ):
            path = self.root / relative
            original = path.read_bytes()
            path.write_bytes(content)
            with self.subTest(file=relative):
                result = check(self.root)
                self.assertEqual(result["status"], "FAIL")
                self.assertIn(expected, " ".join(result["errors"]))
            path.write_bytes(original)
        (self.root / "src/example_project/cli.py").unlink()
        self.assertEqual(check(self.root)["status"], "FAIL")

    def test_check_never_executes_project(self):
        self.scaffold()
        for relative in ("scripts/verify.py", "src/example_project/__init__.py", "sitecustomize.py"):
            (self.root / relative).write_text("raise RuntimeError('MUST NOT EXECUTE')\n", encoding="utf-8")
        with mock.patch("subprocess.run", side_effect=AssertionError("execution")):
            self.assertEqual(check(self.root)["status"], "PASS")

    def test_cli_success_and_failure_exit_codes(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(main(["engineering", "init", str(self.root), "--name", "Demo_CLI"]), 0)
        self.assertEqual(json.loads(output.getvalue())["package"], "demo_cli")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["engineering", "check", str(self.root)]), 0)
        (self.root / ".python-version").unlink()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["engineering", "check", str(self.root)]), 2)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["engineering", "init", str(self.root)]), 2)

    @unittest.skipUnless(os.environ.get("CANONRIG_ENGINEERING_INTEGRATION") == "1",
                         "set CANONRIG_ENGINEERING_INTEGRATION=1 for network/wheel/fresh acceptance")
    def test_real_bootstrap_verify_and_fresh_checkout(self):
        if sys.version_info[:3] != (3, 11, 9):
            self.fail("integration requires CPython 3.11.9")
        self.scaffold("Acceptance_CLI")
        def run(*command):
            subprocess.run(command, cwd=self.root, check=True)
        run(sys.executable, str(self.root / "scripts/bootstrap.py"))
        run(sys.executable, str(self.root / "scripts/test.py"))
        run(sys.executable, str(self.root / "scripts/verify.py"))
        # Identity exists only in this disposable test repository, never the template.
        run("git", "init", "--quiet")
        run("git", "add", ".")
        run("git", "-c", "user.name=Scaffold Test", "-c", "user.email=scaffold@example.invalid",
            "commit", "--quiet", "-m", "Scaffold acceptance fixture")
        run(sys.executable, str(self.root / "scripts/fresh.py"))
        dirty = self.root / "untracked.txt"
        dirty.write_text("dirty\n", encoding="utf-8")
        failed = subprocess.run([sys.executable, str(self.root / "scripts/fresh.py")],
                                cwd=self.root, capture_output=True)
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn(b"clean committed Git checkout", failed.stderr)


if __name__ == "__main__":
    unittest.main()
