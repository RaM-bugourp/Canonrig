#!/usr/bin/env python3
"""Create a local, hash-locked environment and install the actual project wheel."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import traceback
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PYTHON = (3, 11, 9)


def configure_temp():
    # Keep subprocess scratch files inside the ignored project artifact boundary.
    scratch = Path(os.environ.get("CANONRIG_SCRATCH", str(ROOT / "artifacts" / "tmp"))).resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    os.environ["CANONRIG_SCRATCH"] = str(scratch)
    for key in ("TMPDIR", "TMP", "TEMP"):
        os.environ[key] = str(scratch)
    tempfile.tempdir = str(scratch)
    return scratch


def require_python():
    if sys.version_info[:3] != PYTHON:
        raise RuntimeError(f"Python 3.11.9 required; got {sys.version.split()[0]}")
    configure_temp()


def venv_python(path):
    return Path(path) / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def clean_env():
    env = os.environ.copy()
    for key in ("PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP", "PIP_TARGET", "PIP_PREFIX", "PIP_USER"):
        env.pop(key, None)
    env.update(PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1", PIP_DISABLE_PIP_VERSION_CHECK="1")
    scratch = configure_temp()
    env.update(TMPDIR=str(scratch), TMP=str(scratch), TEMP=str(scratch), PIP_CACHE_DIR=str(scratch / "pip-cache"))
    return env


def run(command, *, cwd=ROOT, log=None):
    command = [str(x) for x in command]
    print("+ " + " ".join(command), flush=True)
    handle = None
    try:
        if log:
            Path(log).parent.mkdir(parents=True, exist_ok=True)
            handle = Path(log).open("w", encoding="utf-8", newline="\n")
        process = subprocess.Popen(command, cwd=cwd, env=clean_env(), text=True, encoding="utf-8", errors="replace", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        lines = []
        for line in process.stdout:
            lines.append(line)
            if handle:
                handle.write(line)
                handle.flush()
        returncode = process.wait()
        stdout = "".join(lines)
    finally:
        if handle:
            handle.close()
    if returncode:
        print(stdout, file=sys.stderr)
        raise RuntimeError(f"command failed ({returncode}): {' '.join(command)}")
    return stdout


def write_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def installed_probe(python):
    with tempfile.TemporaryDirectory(prefix="canonrig-installed-", dir=ROOT.parent) as td:
        code = "import canonrig,json,pathlib,sys; p=pathlib.Path(canonrig.__file__).resolve(); assert 'site-packages' in p.parts, str(p); print(json.dumps({'python':sys.version.split()[0],'installed_package':str(p)}))"
        result = json.loads(run([python, "-I", "-c", code], cwd=td))
        run([python, "-I", "-m", "canonrig", "--help"], cwd=td)
        fixture = ROOT / "examples/issue-triage.workflow.json"
        if fixture.exists():
            validation = json.loads(run([python, "-I", "-m", "canonrig", "workflow", "validate", fixture], cwd=td))
            if validation.get("status") != "PASS":
                raise RuntimeError("installed CLI rejected the packaged workflow fixture")
            result["workflow_validation"] = validation["status"]
        launcher = Path(python).parent / ("canonrig.exe" if os.name == "nt" else "canonrig")
        run([launcher, "--help"], cwd=td)
        return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--venv", type=Path, default=ROOT / ".venv")
    parser.add_argument("--security", action="store_true", help="also install the hash-locked pip-audit closure")
    args = parser.parse_args(argv)
    envdir = args.venv.resolve()
    output = envdir / "artifacts" / "bootstrap"
    output.mkdir(parents=True, exist_ok=True)
    summary = {"status": "FAIL", "stage": "python", "python_required": "3.11.9", "stages": []}
    try:
        require_python()
        python = venv_python(envdir)
        summary["stage"] = "venv"
        if not python.exists():
            run([sys.executable, "-I", "-m", "venv", envdir])
        actual = run([python, "-I", "-c", "import sys; print('.'.join(map(str,sys.version_info[:3])))"]).strip()
        if actual != "3.11.9":
            raise RuntimeError(f"existing venv is Python {actual}; use a fresh --venv")
        summary["stage"] = "locked-tools"
        # -I ignores PYTHONUTF8; -X utf8 keeps pip logs readable on non-UTF-8 locales.
        for lock in ["requirements-dev.lock"] + (["requirements-security.lock"] if args.security else []):
            run([python, "-I", "-X", "utf8", "-m", "pip", "--isolated", "install", "--cache-dir", configure_temp() / "pip-cache", "--require-hashes", "--only-binary=:all:", "-r", ROOT / lock], log=output / (lock + ".log"))
            summary["stages"].append(lock)
        summary["stage"] = "wheel-build"
        with tempfile.TemporaryDirectory(prefix="canonrig-wheel-", dir=configure_temp()) as td:
            run([python, "-I", "-X", "utf8", "-m", "pip", "--isolated", "wheel", "--cache-dir", configure_temp() / "pip-cache", "--no-deps", "--no-build-isolation", "--wheel-dir", td, "--no-cache-dir", ROOT], cwd=td, log=output / "wheel.log")
            wheels = list(Path(td).glob("canonrig-*.whl"))
            if len(wheels) != 1:
                raise RuntimeError("expected exactly one Canonrig wheel")
            resources = ROOT / "src/canonrig/_templates"
            with zipfile.ZipFile(wheels[0]) as wheel:
                names = set(wheel.namelist())
                expected = [p.relative_to(ROOT / "src").as_posix() for p in resources.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"] if resources.exists() else []
                missing = sorted(set(expected) - names)
                if missing:
                    raise RuntimeError("wheel missing template resources: " + ", ".join(missing))
                summary["wheel_template_resources"] = len(expected)
            summary["stage"] = "wheel-install"
            run([python, "-I", "-X", "utf8", "-m", "pip", "--isolated", "install", "--cache-dir", configure_temp() / "pip-cache", "--no-deps", "--force-reinstall", wheels[0]], cwd=td, log=output / "install.log")
        summary["stage"] = "installed-cli"
        summary["probe"] = installed_probe(python)
        summary.update(status="PASS", stage="complete", venv=str(envdir))
        return 0
    except Exception as exc:
        summary["error"] = str(exc)
        traceback.print_exc()
        print(f"BOOTSTRAP FAIL [{summary['stage']}]: {exc}", file=sys.stderr)
        return 1
    finally:
        write_json(output / "summary.json", summary)
        print(f"Bootstrap summary: {output / 'summary.json'}", flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
