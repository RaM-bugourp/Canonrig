import json
from pathlib import Path
import stat
import tempfile
import unittest
import zipfile

from canonrig.errors import CANONRIGError
from canonrig.manifest import load_manifest
from canonrig.snapshot import load_snapshot
from canonrig.util import valid_relpath, sha256_file
from .helpers import manifest


class PortablePathTests(unittest.TestCase):
    def test_literal_paths(self):
        for value in ("a", "dir/file.md", "目录/含 空格.svg", "a..b", ".hidden"):
            with self.subTest(value=value):
                self.assertTrue(valid_relpath(value))

    def test_windows_and_normalization_aliases(self):
        for value in ("", "/a", "//host/share", "a//b", "./a", "a/./b", "a/../b", "a/", "C:a", "C:/a", "a:b", "a\\b", "a\x00b", "a\nb", "a\x7fb", "a\ud800", "CON", "nul.txt", "a/LPT1.txt", "COM¹.txt", "a.", "a ", "a/<x>"):
            with self.subTest(value=repr(value)):
                self.assertFalse(valid_relpath(value))


class PortableSnapshotTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def snapshot(self, entries):
        target = self.root / "snapshot.zip"
        with zipfile.ZipFile(target, "w") as archive:
            for name, data in entries:
                archive.writestr(name, data)
        config = manifest("snapshot.zip", "zip")
        config["source"]["sha256"] = sha256_file(target)
        path = self.root / "manifest.json"
        path.write_text(json.dumps(config), encoding="utf-8")
        return load_manifest(path)

    def test_raw_crlf_is_preserved(self):
        self.assertEqual(load_snapshot(self.snapshot([("图形.svg", b"<svg>\r\n</svg>\r\n")])), {"图形.svg": "<svg>\r\n</svg>\r\n"})

    def test_directory_entries_are_checked(self):
        for name in ("../", "/absolute/", "a//", "NUL/", "a./"):
            with self.subTest(name=name), self.assertRaises(CANONRIGError):
                load_snapshot(self.snapshot([(name, b"")]))

    def test_case_unicode_and_file_directory_collisions(self):
        cases = [
            [("A/x", b"x"), ("a/y", b"y")],
            [("é.txt", b"x"), ("e\u0301.txt", b"x")],
            [("a", b"x"), ("a/b", b"x")],
            [("a/b", b"x"), ("a", b"x")],
            [("a/", b""), ("a", b"x")],
        ]
        for entries in cases:
            with self.subTest(entries=entries), self.assertRaises(CANONRIGError):
                load_snapshot(self.snapshot(entries))

    def test_explicit_directory_after_file_is_valid(self):
        self.assertEqual(load_snapshot(self.snapshot([("a/b", b"x"), ("a/", b"")])), {"a/b": "x"})

    def test_special_zip_members_rejected(self):
        for mode in (stat.S_IFLNK, stat.S_IFIFO, stat.S_IFCHR):
            info = zipfile.ZipInfo("special")
            info.create_system = 3
            info.external_attr = (mode | 0o644) << 16
            with self.subTest(mode=mode), self.assertRaises(CANONRIGError):
                load_snapshot(self.snapshot([(info, b"payload")]))

    def test_source_symlink_rejected_if_available(self):
        target = self.root / "real"
        target.mkdir()
        (target / "x").write_bytes(b"x")
        try:
            (self.root / "linked").symlink_to(target, target_is_directory=True)
        except OSError:
            self.skipTest("native symlink permission unavailable")
        config = manifest("linked", "directory")
        path = self.root / "manifest.json"
        path.write_text(json.dumps(config), encoding="utf-8")
        with self.assertRaises(CANONRIGError):
            load_snapshot(load_manifest(path))
