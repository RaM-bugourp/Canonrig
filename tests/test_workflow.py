import hashlib, json, os, socket, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from canonrig.workflow import load, validate_workflow, run_workflow, replay, mutate, promote
from canonrig.errors import CANONRIGError
from canonrig.util import canonical_json

ROOT=Path(__file__).resolve().parents[1]
class WorkflowTests(unittest.TestCase):
    def setUp(self): self.w=load(ROOT/"examples/issue-triage.workflow.json"); self.d=tempfile.TemporaryDirectory(); self.addCleanup(self.d.cleanup)
    def copy_case(self, mutate_contract=None):
        root=Path(self.d.name)/str(len(list(Path(self.d.name).iterdir()))); (root/"contracts").mkdir(parents=True)
        raw=(ROOT/"examples/contracts/fixture.classify.contract.json").read_bytes(); contract=json.loads(raw)
        if mutate_contract: mutate_contract(contract); raw=canonical_json(contract).encode()
        (root/"contracts/c.json").write_bytes(raw)
        w=json.loads(json.dumps(self.w)); w["steps"][0]["contract_ref"]="contracts/c.json"; w["steps"][0]["contract_digest"]=hashlib.sha256(raw).hexdigest()
        p=root/"case.json"; p.write_text(canonical_json(w),encoding="utf-8"); return load(p),contract
    def test_fixture_and_replay(self):
        p=Path(self.d.name)/"j"; result=run_workflow(self.w,p); self.assertEqual(result["state"],"SUCCEEDED"); self.assertEqual(replay(p)["terminal_digest"],result["terminal_digest"])
    def test_shadow_success_and_mismatch(self):
        p=Path(self.d.name)/"s"; self.assertEqual(run_workflow(self.w,p,adapter="shadow")["state"],"SUCCEEDED")
        w,_=self.copy_case(); w["steps"][0]["fixture"]["response"]={"label":"question"}; self.assertEqual(run_workflow(w,Path(self.d.name)/"m",adapter="shadow")["results"][0]["error_code"],"SHADOW_MISMATCH")
    def test_no_network_entry(self):
        with patch.object(socket.socket,"connect",side_effect=AssertionError("network")):
            run_workflow(self.w,Path(self.d.name)/"offline",adapter="fixture")
    def test_path_escape_absolute_digest_and_symlink_rejected(self):
        for ref in ("../x.json",str((ROOT/"templates/TOOL-CONTRACT.json").resolve()),"contracts\\x.json"):
            w,_=self.copy_case(); w["steps"][0]["contract_ref"]=ref
            with self.subTest(ref=ref),self.assertRaises(CANONRIGError): validate_workflow(w)
        w,_=self.copy_case(); w["steps"][0]["contract_digest"]="0"*64
        with self.assertRaises(CANONRIGError):validate_workflow(w)
        if hasattr(os,"symlink"):
            w,_=self.copy_case(); target=w.case_path.parent/"contracts/c.json"; link=w.case_path.parent/"contracts/link.json"
            try: os.symlink(target,link)
            except OSError: self.skipTest("symlink unavailable")
            w["steps"][0]["contract_ref"]="contracts/link.json"
            with self.assertRaises(CANONRIGError):validate_workflow(w)
    def test_contract_type_and_inline_legacy_rejected(self):
        w,_=self.copy_case(lambda c:c.update(timeout_ms="UNKNOWN"))
        with self.assertRaises(CANONRIGError):validate_workflow(w)
        w=json.loads(json.dumps(self.w)); w["steps"][0]["input_schema"]={}
        with self.assertRaises(CANONRIGError):validate_workflow(w)
    def test_timeout_and_conditions(self):
        w,_=self.copy_case(); w["steps"][0]["fixture"]["elapsed_ms"]=1001
        self.assertEqual(run_workflow(w,Path(self.d.name)/"t")["results"][0]["error_code"],"TIMEOUT")
        w,_=self.copy_case(lambda c:c.update(preconditions=[{"path":"missing","operator":"exists","value":True}]))
        self.assertEqual(run_workflow(w,Path(self.d.name)/"pre")["results"][0]["error_code"],"PRECONDITION_FAILED")
        w,_=self.copy_case(lambda c:c.update(postconditions=[{"path":"label","operator":"equals","value":"question"}]))
        self.assertEqual(run_workflow(w,Path(self.d.name)/"post")["results"][0]["error_code"],"POSTCONDITION_FAILED")
    def test_write_scope_idempotency_and_key_redaction(self):
        w,_=self.copy_case(lambda c:c.update(side_effect="reversible-write")); blocked=run_workflow(w,Path(self.d.name)/"b"); self.assertEqual(blocked["state"],"BLOCKED"); self.assertEqual(blocked["results"][0]["error_code"],"SCOPE_DENIED")
        p=Path(self.d.name)/"key"; r=run_workflow(w,p,write_scope=True,dry_run=False,idempotency_key="never-log-me"); self.assertEqual(r["state"],"SUCCEEDED"); self.assertNotIn("never-log-me",p.read_text())
        w,_=self.copy_case(lambda c:c.update(side_effect="reversible-write",idempotent=False)); r=run_workflow(w,Path(self.d.name)/"nok",write_scope=True,dry_run=False,idempotency_key="x"); self.assertEqual(r["results"][0]["error_code"],"IDEMPOTENCY_REQUIRED")
    def test_journal_provenance_tamper_and_no_clobber(self):
        p=Path(self.d.name)/"j"; run_workflow(self.w,p); rows=[json.loads(x) for x in p.read_text().splitlines()]; rows[4]["adapter_id"]="fake"; p.write_text("".join(canonical_json(x) for x in rows))
        with self.assertRaises(CANONRIGError):replay(p)
        with self.assertRaises(CANONRIGError):run_workflow(self.w,p)
    def test_mutation_promotion_fail_closed(self):
        p=Path(self.d.name)/"base"; run_workflow(self.w,p); r=mutate(self.w); self.assertEqual(promote(r,self.w,p)["decision"],"ACCEPT")
        r["baseline_state"]="FAILED"
        with self.assertRaises(CANONRIGError): promote(r,self.w,p)
        r=mutate(self.w); r["results"][0]["evidence_digest"]="0"*64
        with self.assertRaises(CANONRIGError):promote(r,self.w,p)
    def test_cli_and_output_no_clobber(self):
        from canonrig.cli import main
        p=Path(self.d.name)/"out"; p.write_text("sentinel")
        self.assertEqual(main(["workflow","mutate",str(ROOT/"examples/issue-triage.workflow.json"),"--output",str(p)]),2); self.assertEqual(p.read_text(),"sentinel")
