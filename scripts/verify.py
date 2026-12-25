#!/usr/bin/env python3
"""One deterministic, offline acceptance entry point."""
import compileall, io, json, os, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from canonrig.evaluator import evaluate_case
from canonrig.mutation import generate_mutations
from canonrig.promotion import decide
from canonrig.report import markdown
from canonrig.util import canonical_json, dump_json

def run_tests():
    suite=unittest.defaultTestLoader.discover(str(ROOT/"tests"), top_level_dir=str(ROOT))
    stream=io.StringIO(); result=unittest.TextTestRunner(stream=stream, verbosity=1).run(suite)
    if not result.wasSuccessful():
        print(stream.getvalue(), file=sys.stderr)
        raise SystemExit("unittest failed")
    return {"run": result.testsRun, "skipped": len(result.skipped), "failures": len(result.failures), "errors": len(result.errors)}

def scan():
    excluded={"release","evidence","examples","__pycache__",".inspect-case",".debug-mut"}
    abs_rx=re.compile(r"(?i)(?:[A-Z]:[\\/](?:c[\\/])?Users[\\/]Rick[\\/]|/home/rick/|/Users/Rick/)")
    secret_rx=re.compile(r"(?i)(?:BEGIN (?:RSA |OPENSSH )?PRIVATE KEY|(?:api[_-]?key|token|password)\s*[:=]\s*[A-Za-z0-9_-]{20,})")
    bad=[]
    for p in ROOT.rglob("*"):
        if not p.is_file() or any(x in excluded for x in p.relative_to(ROOT).parts): continue
        if p.suffix.lower() in {".zip",".pyc"}: continue
        try: text=p.read_text(encoding="utf-8")
        except UnicodeDecodeError: continue
        is_scanner_source=p.suffix==".py" and any(x in p.parts for x in ("src","scripts","tests"))
        if abs_rx.search(text) and not is_scanner_source: bad.append(f"absolute:{p.relative_to(ROOT)}")
        if secret_rx.search(text) and not is_scanner_source: bad.append(f"secret:{p.relative_to(ROOT)}")
        if p.name=="LOCAL-BINDINGS.local.md": bad.append(f"local:{p.relative_to(ROOT)}")
    if bad: raise SystemExit("portable scan failed: "+", ".join(bad))

def main():
    if not compileall.compile_dir(ROOT/"src",quiet=1): raise SystemExit("compileall failed")
    test_summary=run_tests()
    cp=subprocess.run([sys.executable,"scripts/partition_selftest.py"],cwd=ROOT)
    if cp.returncode: raise SystemExit("partition selftest failed")
    examples=ROOT/"examples"; examples.mkdir(exist_ok=True)
    baseline=evaluate_case(ROOT/"cases/media-crossmodal/manifest.json")
    if baseline["status"]!="PASS": raise SystemExit("baseline failed")
    dump_json(examples/"baseline.json",baseline); (examples/"baseline.md").write_text(markdown(baseline),encoding="utf-8",newline="\n")
    with tempfile.TemporaryDirectory() as td:
        manifests=generate_mutations(ROOT/"cases/media-crossmodal/manifest.json",Path(td)/"mutations")
        results=[]
        for mp in manifests:
            r=evaluate_case(mp); results.append({"mutation":Path(mp).parent.name,"status":r["status"],"killed":r["status"]=="FAIL","hard_failures":r["hard_gates"]["failures"]})
    killed=sum(x["killed"] for x in results); rate=killed/len(results)
    if rate!=1.0: raise SystemExit("mutation kill rate below 100%")
    candidate=json.loads(canonical_json(baseline));candidate["case_id"]="candidate-demo";candidate["mutation_summary"]={"killed":killed,"total":len(results),"kill_rate":rate}
    baseline_demo=json.loads(canonical_json(baseline));baseline_demo["mutation_summary"]={"killed":killed,"total":len(results),"kill_rate":rate}
    dump_json(examples/"candidate.json",candidate); dump_json(examples/"mutation-results.json",{"schema_version":"canonrig.mutations/v1","killed":killed,"total":len(results),"kill_rate":rate,"results":results})
    promotion=decide(examples/"baseline-with-mutations.json",examples/"candidate.json",ROOT/"policy/default-policy.json") if False else None
    dump_json(examples/"baseline-with-mutations.json",baseline_demo)
    promotion=decide(examples/"baseline-with-mutations.json",examples/"candidate.json",ROOT/"policy/default-policy.json")
    if promotion["decision"]!="ACCEPT": raise SystemExit("promotion demo rejected")
    dump_json(examples/"promotion.json",promotion)
    (examples/"promotion.md").write_text("# Promotion demo\n\nDecision: **ACCEPT**\n\nThis is a decision only; no framework or case was changed.\n",encoding="utf-8",newline="\n")
    scan()
    summary={"schema_version":"canonrig.acceptance/v1","status":"PASS","python":sys.version.split()[0],"tests":test_summary["run"],"test_summary":test_summary,"baseline":{"status":baseline["status"],"score":baseline["score"],"hard_gates":baseline["hard_gates"],"zones":baseline["zones"]},"mutations":{"killed":killed,"total":len(results),"kill_rate":rate},"promotion":promotion,"not_run":["real provider","GUI/human keyboard","capacity/load","production/deployment","network services","Linux/macOS dynamic execution"]}
    evidence=ROOT/"evidence";evidence.mkdir(exist_ok=True);dump_json(evidence/"final-acceptance.json",summary)
    lines=["# FINAL ACCEPTANCE","",f"- Overall: **PASS**",f"- Python: `{summary['python']}`",f"- Unit tests: **{test_summary['run']}** (skipped: {test_summary['skipped']})",f"- Baseline: **{baseline['status']}**, score **{baseline['score']:.2f}**, hard gates **PASS**",f"- Mutation kill: **{killed}/{len(results)} ({rate:.0%})**",f"- Promotion demo: **{promotion['decision']}**; decision only", "","## Zone results","","| Zone | Status |","|---|---|"]+[f"| {z} | {v['status']} |" for z,v in baseline["zones"].items()]+["","## NOT-RUN boundaries"]+[f"- {x}" for x in summary["not_run"]]+["","Governance sample PASS does not prove provider, GUI, capacity, deployment, or production behavior."]
    (evidence/"FINAL-ACCEPTANCE.md").write_text("\n".join(lines)+"\n",encoding="utf-8",newline="\n")
    print(canonical_json(summary),end="")
    return 0
if __name__=="__main__": raise SystemExit(main())
