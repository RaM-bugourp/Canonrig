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
from .util import canonical_json, dump_json

def _write(path,text):
    if path: Path(path).parent.mkdir(parents=True,exist_ok=True); Path(path).write_text(text,encoding="utf-8",newline="\n")
    else: sys.stdout.write(text)

def main(argv=None):
    p=argparse.ArgumentParser(prog="python -m canonrig"); s=p.add_subparsers(dest="command",required=True)
    v=s.add_parser("validate"); v.add_argument("manifest")
    e=s.add_parser("evaluate"); e.add_argument("manifest"); e.add_argument("--output")
    m=s.add_parser("mutate"); m.add_argument("manifest"); m.add_argument("--output",required=True)
    pr=s.add_parser("promote"); pr.add_argument("baseline"); pr.add_argument("candidate"); pr.add_argument("--policy",required=True); pr.add_argument("--output")
    r=s.add_parser("report"); r.add_argument("run"); r.add_argument("--output")
    a=p.parse_args(argv)
    try:
        if a.command=="validate": load_manifest(a.manifest); _write(None,canonical_json({"status":"PASS","manifest":a.manifest}))
        elif a.command=="evaluate": _write(a.output,canonical_json(evaluate_case(a.manifest)))
        elif a.command=="mutate": _write(None,canonical_json({"status":"PASS","manifests":generate_mutations(a.manifest,a.output)}))
        elif a.command=="promote": _write(a.output,canonical_json(decide(a.baseline,a.candidate,a.policy)))
        elif a.command=="report": _write(a.output,markdown(json.loads(Path(a.run).read_text(encoding="utf-8"))))
        return 0
    except (CANONRIGError,OSError,UnicodeError,json.JSONDecodeError,KeyError) as ex:
        sys.stderr.write(f"CANONRIG ERROR: {ex}\n"); return 2
