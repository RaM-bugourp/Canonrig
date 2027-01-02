import argparse
import json
import sys
from pathlib import Path
from .errors import CANONRIGError
from .evaluator import evaluate_case
from .manifest import load_manifest
from .mutation import generate_mutations
from .promotion import decide
from .report import markdown
from .util import canonical_json, write_text_new
from .workflow import load as load_workflow, validate_workflow, run_workflow, replay, mutate as mutate_workflow, promote as promote_workflow

def _write(path,text):
    if path: write_text_new(path,text)
    else: sys.stdout.write(text)

def main(argv=None):
    p=argparse.ArgumentParser(prog="python -m canonrig"); s=p.add_subparsers(dest="command",required=True)
    v=s.add_parser("validate"); v.add_argument("manifest")
    e=s.add_parser("evaluate"); e.add_argument("manifest"); e.add_argument("--output")
    m=s.add_parser("mutate"); m.add_argument("manifest"); m.add_argument("--output",required=True)
    pr=s.add_parser("promote"); pr.add_argument("baseline"); pr.add_argument("candidate"); pr.add_argument("--policy",required=True); pr.add_argument("--output")
    r=s.add_parser("report"); r.add_argument("run"); r.add_argument("--output")
    wf=s.add_parser("workflow"); ws=wf.add_subparsers(dest="workflow_command",required=True)
    wv=ws.add_parser("validate"); wv.add_argument("case"); wv.add_argument("--contracts-root")
    wr=ws.add_parser("run"); wr.add_argument("case"); wr.add_argument("--journal",required=True); wr.add_argument("--write-scope",action="store_true"); wr.add_argument("--no-dry-run",action="store_true"); wr.add_argument("--contracts-root"); wr.add_argument("--adapter",choices=("fixture","shadow"),default="fixture"); wr.add_argument("--idempotency-key")
    sh=ws.add_parser("shadow"); sh.add_argument("case"); sh.add_argument("--journal",required=True); sh.add_argument("--contracts-root")
    wp=ws.add_parser("replay"); wp.add_argument("journal")
    wm=ws.add_parser("mutate"); wm.add_argument("case"); wm.add_argument("--output",required=True); wm.add_argument("--contracts-root"); wm.add_argument("--adapter",choices=("fixture","shadow"),default="fixture")
    wpr=ws.add_parser("promote"); wpr.add_argument("mutations"); wpr.add_argument("--case",required=True); wpr.add_argument("--journal",required=True); wpr.add_argument("--contracts-root")
    engineering=s.add_parser("engineering"); engineering_commands=engineering.add_subparsers(dest="engineering_command",required=True)
    engineering_init=engineering_commands.add_parser("init"); engineering_init.add_argument("destination"); engineering_init.add_argument("--name",default="example-project")
    engineering_check=engineering_commands.add_parser("check"); engineering_check.add_argument("root")
    a=p.parse_args(argv)
    try:
        if a.command=="engineering":
            from .engineering import init, check
            result=init(a.destination,a.name) if a.engineering_command=="init" else check(a.root)
            _write(None,canonical_json(result))
            return 0 if result["status"]=="PASS" else 2
        if a.command=="validate": load_manifest(a.manifest); _write(None,canonical_json({"status":"PASS","manifest":a.manifest}))
        elif a.command=="evaluate": _write(a.output,canonical_json(evaluate_case(a.manifest)))
        elif a.command=="mutate": _write(None,canonical_json({"status":"PASS","manifests":generate_mutations(a.manifest,a.output)}))
        elif a.command=="promote": _write(a.output,canonical_json(decide(a.baseline,a.candidate,a.policy)))
        elif a.command=="report": _write(a.output,markdown(json.loads(Path(a.run).read_text(encoding="utf-8"))))
        elif a.command=="workflow":
            if a.workflow_command=="validate":
                w=load_workflow(a.case); validate_workflow(w,a.contracts_root); _write(None,canonical_json({"status":"PASS","workflow_id":w["id"],"state":"VALIDATED","claims_boundary":w["claims_boundary"]}))
            elif a.workflow_command=="run": _write(None,canonical_json(run_workflow(load_workflow(a.case),a.journal,a.write_scope,not a.no_dry_run,contracts_root=a.contracts_root,adapter=a.adapter,idempotency_key=a.idempotency_key)))
            elif a.workflow_command=="shadow": _write(None,canonical_json(run_workflow(load_workflow(a.case),a.journal,contracts_root=a.contracts_root,adapter="shadow")))
            elif a.workflow_command=="replay": _write(None,canonical_json(replay(a.journal)))
            elif a.workflow_command=="mutate":
                result=mutate_workflow(load_workflow(a.case),a.contracts_root,a.adapter); _write(a.output,canonical_json(result))
            elif a.workflow_command=="promote": _write(None,canonical_json(promote_workflow(json.loads(Path(a.mutations).read_text(encoding="utf-8")),load_workflow(a.case),a.journal,a.contracts_root)))
        return 0
    except (CANONRIGError,OSError,UnicodeError,json.JSONDecodeError,KeyError,TypeError,ValueError) as ex:
        sys.stderr.write(f"CANONRIG ERROR: {ex}\n"); return 2
