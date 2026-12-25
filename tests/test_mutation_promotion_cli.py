import json,tempfile,unittest
from pathlib import Path
from canonrig.cli import main
from canonrig.evaluator import evaluate_case
from canonrig.mutation import MUTATIONS,generate_mutations
from canonrig.promotion import decide
from canonrig.util import dump_json
from .helpers import workspace

class MutationPromotionTests(unittest.TestCase):
    def setUp(self): self.d=tempfile.TemporaryDirectory();self.addCleanup(self.d.cleanup);self.m=workspace(self.d.name)
    def test_nine_mutations(self): self.assertEqual(len(generate_mutations(self.m,Path(self.d.name)/"out")),9)
    def test_original_unchanged(self):
        before={p.name:p.read_bytes() for p in (Path(self.d.name)/"snapshot").iterdir()};generate_mutations(self.m,Path(self.d.name)/"out");after={p.name:p.read_bytes() for p in (Path(self.d.name)/"snapshot").iterdir()};self.assertEqual(before,after)
    def test_all_mutations_killed(self):
        paths=generate_mutations(self.m,Path(self.d.name)/"out");self.assertTrue(all(evaluate_case(p)["status"]=="FAIL" for p in paths))
    def test_existing_output_refused(self):
        out=Path(self.d.name)/"out";out.mkdir()
        with self.assertRaises(ValueError):generate_mutations(self.m,out)
    def prep(self,score=100,kill=1.0,status="PASS"):
        r=evaluate_case(self.m);r["score"]=score;r["status"]=status;r["mutation_summary"]={"kill_rate":kill};return r
    def paths(self,b,c):
        bp=Path(self.d.name)/"b.json";cp=Path(self.d.name)/"c.json";pp=Path(self.d.name)/"p.json";dump_json(bp,b);dump_json(cp,c);dump_json(pp,{"minimum_score":90,"minimum_mutation_kill_rate":1.0,"non_regression":True});return bp,cp,pp
    def test_promotion_accept(self): self.assertEqual(decide(*self.paths(self.prep(),self.prep()))["decision"],"ACCEPT")
    def test_promotion_reject_score(self): self.assertEqual(decide(*self.paths(self.prep(),self.prep(80)))["decision"],"REJECT")
    def test_promotion_reject_regression(self): self.assertEqual(decide(*self.paths(self.prep(100),self.prep(95)))["decision"],"REJECT")
    def test_promotion_reject_kill(self): self.assertEqual(decide(*self.paths(self.prep(),self.prep(kill=.8)))["decision"],"REJECT")
    def test_promotion_reject_hard(self):
        c=self.prep();c["hard_gates"]["passed"]=False;self.assertEqual(decide(*self.paths(self.prep(),c))["decision"],"REJECT")
    def test_promotion_no_side_effect(self):
        b,c,p=self.paths(self.prep(),self.prep());before=[x.read_bytes() for x in (b,c,p)];decide(b,c,p);self.assertEqual(before,[x.read_bytes() for x in (b,c,p)])
    def test_cli_validate(self): self.assertEqual(main(["validate",str(self.m)]),0)
    def test_cli_evaluate_output(self): out=Path(self.d.name)/"r.json";self.assertEqual(main(["evaluate",str(self.m),"--output",str(out)]),0);self.assertTrue(out.exists())
    def test_cli_invalid_exit2(self): self.assertEqual(main(["validate",str(Path(self.d.name)/"none")]),2)
