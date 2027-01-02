import hashlib, json, tempfile, unittest
from pathlib import Path

from canonrig.adapter import AdapterResult, FixtureAdapter, ShadowAdapter, value_digest
from canonrig.errors import CANONRIGError
from canonrig.util import canonical_json
from canonrig.workflow import load, mutate, promote, replay, run_workflow, validate_workflow

ROOT = Path(__file__).resolve().parents[1]


class WorkflowHardeningTests(unittest.TestCase):
    def setUp(self):
        self.w = load(ROOT / "examples/issue-triage.workflow.json")
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)

    def copy_case(self, change=None):
        root = Path(self.d.name) / str(len(list(Path(self.d.name).iterdir())))
        (root / "contracts").mkdir(parents=True)
        raw = (ROOT / "examples/contracts/fixture.classify.contract.json").read_bytes()
        contract = json.loads(raw)
        if change:
            change(contract)
            raw = canonical_json(contract).encode()
        (root / "contracts/c.json").write_bytes(raw)
        workflow = json.loads(json.dumps(self.w))
        workflow["steps"][0]["contract_ref"] = "contracts/c.json"
        workflow["steps"][0]["contract_digest"] = hashlib.sha256(raw).hexdigest()
        path = root / "case.json"
        path.write_text(canonical_json(workflow), encoding="utf-8")
        return load(path)

    def test_schema_unknown_keyword_fails_closed(self):
        w = self.copy_case(lambda c: c["input_schema"].update(pattern=".*"))
        with self.assertRaises(CANONRIGError):
            validate_workflow(w)

    def test_schema_additional_output_fails_closed(self):
        w = self.copy_case()
        w["steps"][0]["fixture"]["output"]["extra"] = True
        result = run_workflow(w, Path(self.d.name) / "output-invalid")
        self.assertEqual(result["results"][0]["error_code"], "OUTPUT_INVALID")

    def test_sensitive_input_value_rejected(self):
        w = self.copy_case()
        w["steps"][0]["input"]["text"] = "Bearer abcdefghijklmnopqrstuvwxyz"
        with self.assertRaisesRegex(CANONRIGError, "credential-shaped"):
            validate_workflow(w)

    def test_sensitive_fixture_value_rejected(self):
        w = self.copy_case()
        w["steps"][0]["fixture"]["note"] = "password=hunter2"
        with self.assertRaisesRegex(CANONRIGError, "credential-shaped"):
            validate_workflow(w)

    def test_bad_promotion_object_rejected(self):
        journal = Path(self.d.name) / "baseline"
        run_workflow(self.w, journal)
        result = mutate(self.w)
        result["unexpected"] = True
        with self.assertRaisesRegex(CANONRIGError, "invalid mutation summary"):
            promote(result, self.w, journal)

    def test_baseline_failure_rejects_promotion(self):
        journal = Path(self.d.name) / "failed"
        failed = run_workflow(self.w, journal, faults={"timeout"})
        result = mutate(self.w)
        result["baseline_state"] = "FAILED"
        result["baseline_terminal_digest"] = failed["terminal_digest"]
        unsigned = dict(result)
        unsigned.pop("summary_digest")
        result["summary_digest"] = value_digest(unsigned)
        decision = promote(result, self.w, journal)
        self.assertEqual(decision["decision"], "REJECT")
        self.assertFalse(decision["non_regression"])

    def test_forged_journal_result_even_with_chain_rehash_rejected(self):
        journal = Path(self.d.name) / "journal"
        run_workflow(self.w, journal)
        rows = [json.loads(line) for line in journal.read_text().splitlines()]
        rows[4]["result"] = {"label": "question"}
        for index, row in enumerate(rows):
            row["prev_digest"] = rows[index - 1]["digest"] if index else None
            unsigned = dict(row)
            unsigned.pop("digest")
            row["digest"] = value_digest(unsigned)
        journal.write_text("".join(canonical_json(row) for row in rows), encoding="utf-8")
        with self.assertRaises(CANONRIGError):
            replay(journal)

    def test_journal_no_clobber_preserves_bytes(self):
        journal = Path(self.d.name) / "journal"
        journal.write_bytes(b"sentinel\n")
        with self.assertRaises(CANONRIGError):
            run_workflow(self.w, journal)
        self.assertEqual(journal.read_bytes(), b"sentinel\n")

    def test_mutations_have_real_distinct_terminal_evidence(self):
        result = mutate(self.w)
        digests = [row["terminal_digest"] for row in result["results"]]
        self.assertEqual(result["total"], 8)
        self.assertEqual(result["killed"], 8)
        self.assertEqual(len(set(digests)), 8)
        self.assertNotIn(result["baseline_terminal_digest"], digests)


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.contract = {"timeout_ms": 10}

    def test_fixture_adapter_success(self):
        output, code, detail = FixtureAdapter().execute({"x": 1}, {"output": {"ok": True}}, self.contract)
        self.assertEqual((output, code, detail), ({"ok": True}, None, None))

    def test_fixture_adapter_timeout_and_error(self):
        adapter = FixtureAdapter()
        self.assertEqual(adapter.execute({}, {"elapsed_ms": 11}, self.contract)[1], "TIMEOUT")
        self.assertEqual(adapter.execute({}, {"error": "boom"}, self.contract)[1], "FIXTURE_ERROR")

    def test_shadow_adapter_request_and_response_provenance(self):
        adapter = ShadowAdapter()
        step = {"input": {"x": 1}, "fixture": {"request": {"x": 1}, "output": {"ok": True}}}
        self.assertEqual(adapter.prepare(step, self.contract), {"x": 1})
        self.assertIsNone(adapter.verify({"x": 1}, {"ok": True}, step["fixture"], self.contract))
        self.assertEqual(adapter.verify({"x": 1}, {"ok": False}, step["fixture"], self.contract), "SHADOW_MISMATCH")

    def test_adapter_result_serializes_all_provenance(self):
        result = AdapterResult("FAILED", None, "TIMEOUT", "timed out", "a" * 64, None, "adapter", "1").json()
        self.assertEqual(set(result), {"status", "output", "error_code", "error_detail", "request_digest", "response_digest", "adapter_id", "adapter_version"})
        self.assertEqual(result["adapter_id"], "adapter")
