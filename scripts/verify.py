#!/usr/bin/env python3
"""Offline acceptance; all generated evidence lives under --output."""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bootstrap import ROOT, clean_env, installed_probe, require_python, run, venv_python, write_json


def safe_output(path):
    path = Path(path).resolve()
    if path == ROOT or any(path == ROOT / x or (ROOT / x) in path.parents for x in ("src", "tests", "scripts", "examples", "evidence", "docs", "templates", "schemas", "cases", "policy", "release", ".git", ".github", ".workbench")):
        raise ValueError("--output must be a dedicated artifact directory, outside source/evidence/examples/release")
    return path


def scan():
    from package import payload
    abs_rx = re.compile(r"(?i)(?:[A-Z]:[\\/](?:c[\\/])?Users[\\/]Rick[\\/]|/home/rick/|/Users/Rick/)")
    secret_rx = re.compile(r"(?i)(?:BEGIN (?:RSA |OPENSSH )?PRIVATE KEY|(?:api[_-]?key|token|password)\s*[:=]\s*[A-Za-z0-9_-]{20,})")
    bad = []
    for p in payload():
        parts = p.relative_to(ROOT).parts
        if parts[0] == "examples" or p.suffix.lower() in {".zip", ".pyc"}:
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        scanner_source = p.suffix == ".py" and any(x in parts for x in ("src", "scripts", "tests"))
        if abs_rx.search(text) and not scanner_source:
            bad.append(f"absolute:{p.relative_to(ROOT)}")
        if secret_rx.search(text) and not scanner_source:
            bad.append(f"secret:{p.relative_to(ROOT)}")
        if p.name == "LOCAL-BINDINGS.local.md":
            bad.append(f"local:{p.relative_to(ROOT)}")
    if bad:
        raise RuntimeError("portable scan failed: " + ", ".join(bad))
    return {"status": "PASS"}


def acceptance(output):
    from canonrig.evaluator import evaluate_case
    from canonrig.mutation import generate_mutations
    from canonrig.promotion import decide
    from canonrig.report import markdown
    from canonrig.workflow import load, run_workflow, replay, mutate, promote
    baseline = evaluate_case(ROOT / "cases/media-crossmodal/manifest.json")
    if baseline["status"] != "PASS":
        raise RuntimeError("baseline failed")
    write_json(output / "baseline.json", baseline)
    (output / "baseline.md").write_text(markdown(baseline), encoding="utf-8", newline="\n")
    with tempfile.TemporaryDirectory(prefix="canonrig-mutations-") as td:
        manifests = generate_mutations(ROOT / "cases/media-crossmodal/manifest.json", Path(td) / "mutations")
        results = []
        for manifest in manifests:
            result = evaluate_case(manifest)
            results.append({"mutation": Path(manifest).parent.name, "status": result["status"], "killed": result["status"] == "FAIL", "hard_failures": result["hard_gates"]["failures"]})
    killed = sum(x["killed"] for x in results)
    if not results or killed != len(results):
        raise RuntimeError("mutation kill rate below 100%")
    mutations = {"killed": killed, "total": len(results), "kill_rate": killed / len(results), "results": results}
    write_json(output / "mutation-results.json", mutations)
    candidate = json.loads(json.dumps(baseline))
    candidate["case_id"] = "candidate-demo"
    baseline_demo = json.loads(json.dumps(baseline))
    for obj in (candidate, baseline_demo):
        obj["mutation_summary"] = {k: mutations[k] for k in ("killed", "total", "kill_rate")}
    write_json(output / "candidate.json", candidate)
    write_json(output / "baseline-with-mutations.json", baseline_demo)
    promotion = decide(output / "baseline-with-mutations.json", output / "candidate.json", ROOT / "policy/default-policy.json")
    if promotion["decision"] != "ACCEPT":
        raise RuntimeError("promotion rejected")
    write_json(output / "promotion.json", promotion)
    workflow = load(ROOT / "examples/issue-triage.workflow.json")
    with tempfile.TemporaryDirectory(prefix="canonrig-workflow-") as td:
        journal = Path(td) / "journal.jsonl"
        workflow_run = run_workflow(workflow, journal)
        workflow_replay = replay(journal)
        workflow_mutations = mutate(workflow)
        workflow_promotion = promote(workflow_mutations, workflow, journal)
        shadow = run_workflow(workflow, Path(td) / "shadow.jsonl", adapter="shadow")
    if workflow_run["state"] != "SUCCEEDED" or workflow_replay["final_state"] != "SUCCEEDED" or workflow_mutations["kill_rate"] < .9 or workflow_promotion["decision"] != "ACCEPT" or shadow["state"] != "SUCCEEDED":
        raise RuntimeError("workflow fixture/shadow/replay/mutation/promotion failed")
    return {"baseline": baseline, "mutations": mutations, "promotion": promotion, "workflow": {"run": workflow_run, "replay": workflow_replay, "mutations": workflow_mutations, "promotion": workflow_promotion, "shadow": shadow}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/acceptance")
    args = parser.parse_args(argv)
    python = venv_python(ROOT / ".venv") if sys.prefix == sys.base_prefix else Path(sys.executable)
    if python.exists() and (not sys.flags.isolated or Path(sys.executable).resolve() != python.resolve()):
        return subprocess.call([str(python), "-I", str(Path(__file__).resolve()), *(argv if argv is not None else sys.argv[1:])], cwd=ROOT, env=clean_env())
    summary = {"schema_version": "canonrig.acceptance/v2", "status": "FAIL", "stage": "output", "python": sys.version.split()[0], "stages": [], "platform": platform.system(), "unexecuted_platforms": sorted({"Windows", "Linux", "Darwin"} - {platform.system()}), "not_run": ["real MCP/provider connection", "GUI/human keyboard", "capacity/load", "production/deployment", "network services"]}
    output = None
    try:
        output = safe_output(args.output)
        output.mkdir(parents=True, exist_ok=True)
        def stage(name, fn):
            summary["stage"] = name
            print(f"VERIFY [{name}]", flush=True)
            result = fn()
            summary["stages"].append({"name": name, "status": "PASS"})
            write_json(output / "summary.json", summary)
            return result
        stage("python", require_python)
        summary["installed"] = stage("installed-cli-outside-cwd", lambda: installed_probe(sys.executable))
        stage("tests", lambda: run([sys.executable, "-I", ROOT / "scripts/test.py", "--output", output / "tests"], log=output / "tests.log"))
        summary["test_summary"] = json.loads((output / "tests/summary.json").read_text(encoding="utf-8"))
        summary["tests"] = summary["test_summary"]["tests"]
        stage("partition", lambda: run([sys.executable, "-I", ROOT / "scripts/partition_selftest.py"], log=output / "partition.log"))
        # The byte checker is mandatory in the upgraded tree.
        byte_args = ["--manifest", ROOT / "PACKAGE-SHA256SUMS.txt"] if (ROOT / "PACKAGE-SHA256SUMS.txt").exists() else ["--include-untracked"]
        stage("bytes", lambda: run([sys.executable, "-I", ROOT / "scripts/check_bytes.py", *byte_args], log=output / "bytes.log"))
        summary.update(stage("acceptance", lambda: acceptance(output)))
        stage("portable-scan", scan)
        summary.update(status="PASS", stage="complete")
        return 0
    except Exception as exc:
        summary["error"] = str(exc)
        traceback.print_exc()
        print(f"VERIFY FAIL [{summary['stage']}]: {exc}", file=sys.stderr)
        return 1
    finally:
        if output:
            try:
                write_json(output / "summary.json", summary)
                write_json(output / "final-acceptance.json", summary)
                (output / "FINAL-ACCEPTANCE.md").write_text(f"# Final acceptance\n\n- Status: **{summary['status']}**\n- Stage: `{summary['stage']}`\n- Python: `{summary['python']}`\n- Tests: {summary.get('tests', 'NOT-RUN')}\n\n" + (f"Failure: {summary['error']}\n\n" if "error" in summary else "") + "## NOT-RUN\n\n" + "".join(f"- {item}\n" for item in summary["not_run"]), encoding="utf-8", newline="\n")
                print(f"Acceptance summary: {output / 'summary.json'}", flush=True)
            except OSError as exc:
                print(f"Unable to write acceptance summary: {exc}", file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
