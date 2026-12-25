import json,tempfile,unittest,zipfile
from pathlib import Path
from canonrig.errors import CANONRIGError
from canonrig.manifest import load_manifest
from canonrig.snapshot import load_snapshot
from canonrig.util import valid_relpath
from .helpers import manifest

class SnapshotTests(unittest.TestCase):
    def setup_zip(self,name,data=b"ok"):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);z=Path(d.name)/"x.zip"
        with zipfile.ZipFile(z,"w") as f:f.writestr(name,data)
        m=manifest("x.zip","zip");p=Path(d.name)/"m.json";p.write_text(json.dumps(m),encoding="utf-8");return p
    def test_zip_ok(self): self.assertIn("a.md",load_snapshot(load_manifest(self.setup_zip("a.md"))))
    def test_zip_dotdot(self): self.assertRaises(CANONRIGError,load_snapshot,load_manifest(self.setup_zip("../x")))
    def test_zip_absolute(self): self.assertRaises(CANONRIGError,load_snapshot,load_manifest(self.setup_zip("/x")))
    def test_backslash_path_rejected(self): self.assertFalse(valid_relpath(r"a\b"))
    def test_zip_non_utf8(self): self.assertRaises(CANONRIGError,load_snapshot,load_manifest(self.setup_zip("x",b"\xff")))
    def test_zip_file_limit(self): self.assertRaises(CANONRIGError,load_snapshot,load_manifest(self.setup_zip("x",b"a"*(2*1024*1024+1))))
    def test_hash_mismatch(self):
        p=self.setup_zip("x");m=json.loads(p.read_text());m["source"]["sha256"]="0"*64;p.write_text(json.dumps(m));self.assertRaises(CANONRIGError,load_snapshot,load_manifest(p))
    def test_directory_symlink_if_supported(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);mp=Path(d.name)/"m.json";(Path(d.name)/"snapshot").mkdir();target=Path(d.name)/"t";target.write_text("x")
        try:(Path(d.name)/"snapshot"/"l").symlink_to(target)
        except OSError:self.skipTest("symlink unavailable")
        mp.write_text(json.dumps(manifest()));self.assertRaises(CANONRIGError,load_snapshot,load_manifest(mp))
