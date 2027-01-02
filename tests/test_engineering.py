"""Engineering invariants independent of the developer's working directory."""
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import package as source_package
import verify


class EngineeringTests(unittest.TestCase):
    def test_installed_package_and_cli_outside_checkout(self):
        import canonrig
        self.assertIn("site-packages", Path(canonrig.__file__).resolve().parts)
        with tempfile.TemporaryDirectory(dir=ROOT.parent) as td:
            cp = subprocess.run([sys.executable, "-I", "-m", "canonrig", "--help"], cwd=td, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            self.assertEqual(cp.returncode, 0, cp.stderr)
            self.assertIn("workflow", cp.stdout)

    def test_python_and_runtime_dependencies(self):
        import tomllib
        project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
        self.assertEqual((ROOT / ".python-version").read_text().strip(), "3.11.9")
        self.assertEqual(project["requires-python"], "==3.11.9")
        self.assertEqual(project["dependencies"], [])

    def test_archive_metadata_manifest_and_required_payload(self):
        first = source_package.archive_bytes()
        self.assertEqual(first, source_package.archive_bytes())
        with zipfile.ZipFile(io.BytesIO(first)) as archive:
            names = archive.namelist()
            self.assertEqual(names, sorted(names))
            for name in ("examples/issue-triage.workflow.json", "examples/contracts/fixture.classify.contract.json", "requirements-build.lock", "requirements-dev.lock", "requirements-security.lock", ".python-version", "pyproject.toml", "docs/ADOPTION.md"):
                self.assertIn(name, names)
            self.assertNotIn("sitecustomize.py", names)
            self.assertFalse(any(name.startswith((".venv/", "release/", "evidence/")) for name in names))
            for info in archive.infolist():
                self.assertEqual(info.create_system, 3)
                self.assertEqual(info.compress_type, zipfile.ZIP_STORED)
                self.assertEqual(info.date_time, (2020, 1, 1, 0, 0, 0))
                self.assertEqual(info.external_attr >> 16, 0o100644)
                self.assertEqual(info.extra, b"")
            lines = archive.read(source_package.MANIFEST).decode().splitlines()
            self.assertEqual(len(lines), len(names) - 1)
            for line in lines:
                digest, name = line.split("  ", 1)
                self.assertEqual(hashlib.sha256(archive.read(name)).hexdigest(), digest, name)

    def test_text_policy_and_binary_preservation(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "scripts").mkdir()
            text = root / "scripts/example.py"
            binary = root / "scripts/data.zip"
            text.write_bytes(b"\xef\xbb\xbfhello\r\nworld\r\n")
            binary.write_bytes(b"PK\r\n\x00")
            self.assertEqual(source_package.normalized_bytes(text), b"hello\nworld\n")
            self.assertEqual(source_package.normalized_bytes(binary), b"PK\r\n\x00")
            before = source_package.archive_bytes(root)
            text.write_bytes(b"hello\nworld\n")
            self.assertEqual(before, source_package.archive_bytes(root))
            frozen = root / "examples/contracts/frozen.json"
            frozen.parent.mkdir(parents=True)
            frozen.write_bytes(b'{"fixture":true}\r\n')
            self.assertEqual(source_package.normalized_bytes(frozen), frozen.read_bytes())

    def test_verification_failure_is_recorded_without_source_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            output = Path(td) / "failure"
            env = os.environ.copy()
            env["PATH"] = ""
            # A controlled byte-check failure proves stage reporting/finally recording.
            script = "import pathlib,sys; sys.path.insert(0,sys.argv[1]); import verify; verify.installed_probe=lambda p: (_ for _ in ()).throw(RuntimeError('controlled failure')); raise SystemExit(verify.main(['--output',sys.argv[2]]))"
            cp = subprocess.run([sys.executable, "-I", "-c", script, str(ROOT / "scripts"), str(output)], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            self.assertNotEqual(cp.returncode, 0)
            result = json.loads((output / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(result["status"], "FAIL")
            self.assertEqual(result["stage"], "installed-cli-outside-cwd")
            self.assertIn("controlled failure", result["error"])
        for name in ("examples", "evidence", "src", "release"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                verify.safe_output(ROOT / name)


if __name__ == "__main__":
    unittest.main()
