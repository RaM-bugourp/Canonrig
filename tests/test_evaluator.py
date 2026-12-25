import json,tempfile,unittest
from pathlib import Path
from canonrig.evaluator import evaluate_case
from .helpers import workspace

class EvaluatorTests(unittest.TestCase):
    def setUp(self): self.d=tempfile.TemporaryDirectory();self.addCleanup(self.d.cleanup);self.m=workspace(self.d.name)
    def mutate(self,p,old,new): q=Path(self.d.name)/"snapshot"/p;q.write_text(q.read_text().replace(old,new))
    def test_pass(self): self.assertEqual(evaluate_case(self.m)["status"],"PASS")
    def test_score_100(self): self.assertEqual(evaluate_case(self.m)["score"],100)
    def test_zones_all_present(self): self.assertEqual(len(evaluate_case(self.m)["zones"]),9)
    def test_deterministic(self): self.assertEqual(evaluate_case(self.m),evaluate_case(self.m))
    def test_missing_plan_hard(self): (Path(self.d.name)/"snapshot/PROJECT-PLAN.md").unlink();r=evaluate_case(self.m);self.assertFalse(r["hard_gates"]["passed"])
    def test_owner_kill(self): self.mutate("TASK.md","Owner: team","gone");self.assertEqual(evaluate_case(self.m)["status"],"FAIL")
    def test_ac_kill(self): self.mutate("TASK.md","AC: observable","gone");self.assertEqual(evaluate_case(self.m)["status"],"FAIL")
    def test_route_kill(self): self.mutate("ROUTING.md","route: task","gone");self.assertEqual(evaluate_case(self.m)["status"],"FAIL")
    def test_notrun_false_pass(self): self.mutate("STATUS.md","NOT-RUN","PASS");self.assertEqual(evaluate_case(self.m)["status"],"FAIL")
    def test_absolute_path(self): self.mutate("STATUS.md","# Evidence","C:/Users/Rick/private\n# Evidence");self.assertEqual(evaluate_case(self.m)["status"],"FAIL")
    def test_local_binding(self): (Path(self.d.name)/"snapshot/LOCAL-BINDINGS.local.md").write_text("synthetic");self.assertEqual(evaluate_case(self.m)["status"],"FAIL")
    def test_forbidden(self): self.mutate("STATUS.md","# Evidence","FORBIDDEN_SYNTHETIC");self.assertEqual(evaluate_case(self.m)["status"],"FAIL")
    def test_broken_link(self): self.mutate("PROJECT-PLAN.md","ROUTING.md","missing.md");self.assertEqual(evaluate_case(self.m)["status"],"FAIL")
    def test_memory_missing(self): (Path(self.d.name)/"snapshot/MEMORY.md").unlink();self.assertEqual(evaluate_case(self.m)["status"],"FAIL")
    def test_kind_layers(self): self.assertEqual({c["kind"] for c in evaluate_case(self.m)["cells"]},{"structural","behavioral","external"})
