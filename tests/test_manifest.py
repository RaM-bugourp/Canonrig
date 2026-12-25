import json, tempfile, unittest
from pathlib import Path
from canonrig.errors import CANONRIGError
from canonrig.manifest import load_manifest
from .helpers import manifest

class ManifestTests(unittest.TestCase):
    def write(self,m):
        d=tempfile.TemporaryDirectory(); p=Path(d.name)/"m.json";p.write_text(json.dumps(m),encoding="utf-8");self.addCleanup(d.cleanup);return p
    def test_valid(self): self.assertEqual(load_manifest(self.write(manifest()))["id"],"test-case")
    def test_extra_top_rejected(self): m=manifest();m["extra"]=1;self.assertRaises(CANONRIGError,load_manifest,self.write(m))
    def test_missing_top_rejected(self): m=manifest();del m["routes"];self.assertRaises(CANONRIGError,load_manifest,self.write(m))
    def test_wrong_version(self): m=manifest();m["schema_version"]="v2";self.assertRaises(CANONRIGError,load_manifest,self.write(m))
    def test_bad_id(self): m=manifest();m["id"]="Bad ID";self.assertRaises(CANONRIGError,load_manifest,self.write(m))
    def test_absolute_source(self): m=manifest();m["source"]["path"]="C:/x";self.assertRaises(CANONRIGError,load_manifest,self.write(m))
    def test_traversal_source(self): m=manifest();m["source"]["path"]="../x";self.assertRaises(CANONRIGError,load_manifest,self.write(m))
    def test_backslash_source(self): m=manifest();m["source"]["path"]="a\\b";self.assertRaises(CANONRIGError,load_manifest,self.write(m))
    def test_zone_catalog_exact(self): m=manifest();m["zones"].pop();self.assertRaises(CANONRIGError,load_manifest,self.write(m))
    def test_status_enum(self): m=manifest();m["status_expectations"][0]["expected"]="GREEN";self.assertRaises(CANONRIGError,load_manifest,self.write(m))
    def test_task_extra_rejected(self): m=manifest();m["tasks"][0]["x"]=1;self.assertRaises(CANONRIGError,load_manifest,self.write(m))
    def test_digest_shape(self): m=manifest();m["source"]["sha256"]="ABC";self.assertRaises(CANONRIGError,load_manifest,self.write(m))
