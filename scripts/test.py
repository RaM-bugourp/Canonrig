#!/usr/bin/env python3
"""Official unittest entry point against the installed wheel (optional coverage)."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import traceback
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bootstrap import ROOT, clean_env, require_python, venv_python, write_json


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coverage", action="store_true")
    parser.add_argument("--output", type=Path, default=ROOT / ".venv/artifacts/tests")
    args = parser.parse_args(argv)
    python = venv_python(ROOT / ".venv") if sys.prefix == sys.base_prefix else Path(sys.executable)
    if python.exists() and (not sys.flags.isolated or Path(sys.executable).resolve() != python.resolve()):
        return subprocess.call([str(python), "-I", str(Path(__file__).resolve()), *(argv if argv is not None else sys.argv[1:])], cwd=ROOT, env=clean_env())
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    summary = {"status": "FAIL", "stage": "environment", "tests": 0, "skipped": 0, "failures": 0, "errors": 0}
    coverage = None
    try:
        require_python()
        import canonrig
        if "site-packages" not in Path(canonrig.__file__).resolve().parts:
            raise RuntimeError("tests require the installed wheel; run python scripts/bootstrap.py")
        summary["package"] = str(Path(canonrig.__file__).resolve())
        if args.coverage:
            from coverage import Coverage
            coverage = Coverage(source=["canonrig"], branch=True, data_file=str(output / ".coverage"), config_file=False)
            coverage.start()
        summary["stage"] = "unittest"
        sys.path.insert(0, str(ROOT))
        suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), top_level_dir=str(ROOT))
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        summary.update(tests=result.testsRun, skipped=len(result.skipped), failures=len(result.failures), errors=len(result.errors))
        if coverage:
            coverage.stop()
            coverage.save()
            coverage.json_report(outfile=str(output / "coverage.json"))
            coverage.xml_report(outfile=str(output / "coverage.xml"))
            coverage.report()
        if not result.wasSuccessful() or not result.testsRun:
            raise RuntimeError("unittest failed or discovered no tests")
        summary.update(status="PASS", stage="complete")
        return 0
    except Exception as exc:
        summary["error"] = str(exc)
        traceback.print_exc()
        print(f"TEST FAIL [{summary['stage']}]: {exc}", file=sys.stderr)
        return 1
    finally:
        write_json(output / "summary.json", summary)
        print(json.dumps(summary, sort_keys=True), flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
