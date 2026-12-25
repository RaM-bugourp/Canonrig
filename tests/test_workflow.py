import json, tempfile, unittest
from pathlib import Path
from canonrig.workflow import load, validate_workflow, run_workflow, replay, mutate, promote
from canonrig.errors import CANONRIGError

ROOT=Path(__file__).resolve().parents[1]

class WorkflowTests(unittest.TestCase):
    def setUp(self): self.w=load(ROOT/"examples/issue-triage.workflow.json"); self.d=tempfile.TemporaryDirectory(); self.addCleanup(self.d.cleanup)
    def test_validate(self): self.assertTrue(validate_workflow(self.w))
    def test_run_and_replay_deterministic(self):
        a=Path(self.d.name)/"a.jsonl"; b=Path(self.d.name)/"b.jsonl"
        run_workflow(self.w,a); run_workflow(self.w,b)
        self.assertEqual(a.read_bytes(),b.read_bytes()); self.assertEqual(replay(a),replay(b)); self.assertEqual(replay(a)["final_state"],"SUCCEEDED")
    def test_append_only(self):
        p=Path(self.d.name)/"j.jsonl"; run_workflow(self.w,p)
        with self.assertRaises(CANONRIGError): run_workflow(self.w,p)
    def test_tamper_detected(self):
        p=Path(self.d.name)/"j.jsonl"; run_workflow(self.w,p); rows=p.read_text().splitlines(); obj=json.loads(rows[0]); obj["seq"]=8; rows[0]=json.dumps(obj); p.write_text("\n".join(rows)+"\n")
        with self.assertRaises(CANONRIGError): replay(p)
    def test_result_tamper_truncation_and_reorder_detected(self):
        for mode in ("result","truncate","reorder"):
            p=Path(self.d.name)/(mode+".jsonl"); run_workflow(self.w,p); rows=p.read_text().splitlines()
            if mode=="result": obj=json.loads(rows[4]); obj["result"]={"label":"question"}; rows[4]=json.dumps(obj)
            elif mode=="truncate": rows.pop()
            else: rows[1],rows[2]=rows[2],rows[1]
            p.write_text("\n".join(rows)+"\n")
            with self.assertRaises(CANONRIGError): replay(p)
    def test_strict_workflow_shape(self):
        cases=[]
        w=json.loads(json.dumps(self.w)); w["unknown"]=True; cases.append(w)
        w=json.loads(json.dumps(self.w)); w["initial_state"]="READY"; cases.append(w)
        w=json.loads(json.dumps(self.w)); w["steps"].append(json.loads(json.dumps(w["steps"][0]))); cases.append(w)
        w=json.loads(json.dumps(self.w)); w["steps"][0]["unknown"]=True; cases.append(w)
        for candidate in cases:
            with self.assertRaises(CANONRIGError): validate_workflow(candidate)
    def test_timeout_and_bad_output_fail(self):
        for fault in ("timeout","bad-output","postcondition-mismatch","missing-input"):
            p=Path(self.d.name)/(fault+".jsonl"); self.assertEqual(run_workflow(self.w,p,faults=[fault])["state"],"FAILED")
    def test_unknown_and_irreversible_rejected(self):
        w=json.loads(json.dumps(self.w)); w["steps"][0]["state"]="UNKNOWN"
        with self.assertRaises(CANONRIGError): validate_workflow(w)
        w["steps"][0]["state"]="KNOWN"; w["steps"][0]["side_effect"]="irreversible"
        with self.assertRaises(CANONRIGError): validate_workflow(w)
    def test_non_idempotent_retry_rejected(self):
        w=json.loads(json.dumps(self.w)); w["steps"][0]["retry"]=1; w["steps"][0]["idempotent"]=False
        with self.assertRaises(CANONRIGError): validate_workflow(w)
    def test_write_scope_gate(self):
        w=json.loads(json.dumps(self.w)); w["steps"][0]["side_effect"]="reversible-write"
        p=Path(self.d.name)/"blocked.jsonl"; self.assertEqual(run_workflow(w,p)["state"],"BLOCKED")
    def test_mutation_and_promotion(self):
        result=mutate(self.w); self.assertGreaterEqual(result["kill_rate"],.9); self.assertEqual(promote(result)["decision"],"ACCEPT")
        result["results"][0]["killed"]=False; result["kill_rate"]=.8; self.assertEqual(promote(result)["decision"],"REJECT")
    def test_promotion_rejects_missing_or_forged_summary(self):
        result=mutate(self.w); result["results"].pop(); self.assertEqual(promote(result)["decision"],"REJECT")
        result=mutate(self.w); result["kill_rate"]=1.1; self.assertEqual(promote(result)["decision"],"REJECT")
    def test_cli_commands(self):
        from canonrig.cli import main
        p=Path(self.d.name)/"cli.jsonl"
        self.assertEqual(main(["workflow","validate",str(ROOT/"examples/issue-triage.workflow.json")]),0)
        self.assertEqual(main(["workflow","run",str(ROOT/"examples/issue-triage.workflow.json"),"--journal",str(p)]),0)
        self.assertEqual(main(["workflow","replay",str(p)]),0)
