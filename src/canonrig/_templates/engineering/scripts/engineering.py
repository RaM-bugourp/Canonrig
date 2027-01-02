"""Shared stdlib implementation for the four official engineering entry points."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import venv

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "@@PACKAGE@@"
DISTRIBUTION = "@@DIST@@"


def run(command, *, cwd=ROOT, capture=False):
    print("+", " ".join(map(str, command)), flush=True)
    return subprocess.run(list(map(str, command)), cwd=cwd, check=True,
                          stdout=subprocess.PIPE if capture else None,
                          stderr=subprocess.PIPE if capture else None)


def require_python():
    if sys.version_info[:3] != (3, 11, 9):
        raise ValueError("use CPython 3.11.9 for every engineering entry point")
    if sys.implementation.name != "cpython":
        raise ValueError("use CPython 3.11.9")


def python_in(environment):
    return environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def environment_path(value):
    candidate = Path(value)
    return (ROOT / candidate).absolute() if not candidate.is_absolute() else candidate.absolute()


def pip(python, *arguments):
    # -I ignores ambient PYTHONPATH/user site; pip --isolated ignores user config.
    # -X utf8 keeps pip output readable on non-UTF-8 locales (-I ignores PYTHONUTF8).
    run([python, "-I", "-X", "utf8", "-m", "pip", "--isolated", *arguments])


def bootstrap(environment):
    if environment.exists() or environment.is_symlink():
        raise ValueError(f"venv already exists; choose a new --venv path: {environment}")
    if environment.resolve().is_relative_to(ROOT / "src"):
        raise ValueError("venv must not be inside src")
    venv.EnvBuilder(with_pip=True).create(environment)
    python = python_in(environment)
    pip(python, "install", "--require-hashes", "--only-binary=:all:",
        "-r", ROOT / "requirements-build.lock")
    # Build from a temporary copy so setuptools leaves no build/egg-info in ROOT.
    with tempfile.TemporaryDirectory(prefix="engineering-build-") as temporary:
        source = Path(temporary) / "source"
        source.mkdir()
        shutil.copy2(ROOT / "pyproject.toml", source / "pyproject.toml")
        shutil.copytree(ROOT / "src", source / "src",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.egg-info"))
        wheels = Path(temporary) / "wheels"
        pip(python, "wheel", "--no-deps", "--no-build-isolation", "--no-index",
            "--wheel-dir", wheels, source)
        artifacts = list(wheels.glob("*.whl"))
        if len(artifacts) != 1:
            raise ValueError("build must produce exactly one wheel")
        pip(python, "install", "--no-deps", "--no-index", artifacts[0])
    print(f"PASS: installed wheel in {environment}")


def test(python):
    run([python, "-I", "-m", "unittest", "discover", "-s", ROOT / "tests", "-v"])


def check_text():
    """Enforce UTF-8, LF, no BOM and final LF for the scaffold's text sources."""
    tracked = [ROOT / name for name in (".python-version", ".gitattributes", ".editorconfig", ".gitignore", "pyproject.toml", "requirements-build.lock", "README.md", "LICENSE.example", "CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md")]
    for folder in ("src", "tests", "scripts", ".github"):
        tracked.extend(path for path in (ROOT / folder).rglob("*")
                       if path.is_file() and "__pycache__" not in path.parts
                       and path.suffix not in {".pyc", ".pyo"})
    for path in tracked:
        data = path.read_bytes()
        data.decode("utf-8")
        if data.startswith(b"\xef\xbb\xbf") or b"\r" in data or (data and not data.endswith(b"\n")):
            raise ValueError(f"text must be UTF-8 without BOM, LF and a final newline: {path.relative_to(ROOT)}")


def verify(python):
    check_text()
    with tempfile.TemporaryDirectory(prefix="engineering-outside-") as temporary:
        outside = Path(temporary)
        # Read import location in isolated Python from outside the checkout and
        # assert it belongs to the selected venv, not a source-path injection.
        probe = (
            "import importlib.metadata as m, pathlib, sys; "
            f"import {PACKAGE} as package; "
            "p=pathlib.Path(package.__file__).resolve(); "
            "assert p.is_relative_to(pathlib.Path(sys.prefix).resolve()), p; "
            f"assert m.version('{DISTRIBUTION}') == '0.1.0'; "
            "print(p)"
        )
        run([python, "-I", "-c", probe], cwd=outside)
        command = run([python, "-I", "-m", PACKAGE, "--name", "verification"], cwd=outside, capture=True)
        expected = b"Hello, verification!" + os.linesep.encode("ascii")
        if command.stdout != expected or command.stderr:
            raise ValueError(f"CLI byte contract failed: stdout={command.stdout!r} stderr={command.stderr!r}")
        console = python.parent / (DISTRIBUTION + (".exe" if os.name == "nt" else ""))
        installed = run([console, "--name", "verification"], cwd=outside, capture=True)
        if installed.stdout != expected or installed.stderr:
            raise ValueError("installed console script byte contract failed")
        # Tests themselves are loaded explicitly, never through the checkout cwd.
        run([python, "-I", "-m", "unittest", "discover", "-s", ROOT / "tests", "-v"], cwd=outside)
    print("PASS: isolated wheel import, module/console bytes and tests")


def fresh(ref):
    top = Path(run(["git", "rev-parse", "--show-toplevel"], capture=True).stdout.decode().strip()).resolve()
    if top != ROOT:
        raise ValueError("fresh requires this project to be its own Git repository")
    status = run(["git", "status", "--porcelain", "--untracked-files=all"], capture=True)
    if status.stdout:
        raise ValueError("fresh requires a clean committed Git checkout (including untracked files)")
    commit = run(["git", "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}"], capture=True).stdout.decode().strip()
    with tempfile.TemporaryDirectory(prefix="engineering-fresh-") as temporary:
        clone = Path(temporary) / "checkout"
        run(["git", "clone", "--no-local", "--no-checkout", "--", ROOT, clone])
        run(["git", "checkout", "--detach", commit], cwd=clone)
        clean = run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=clone, capture=True)
        if clean.stdout:
            raise ValueError("fresh clone was not clean")
        run([sys.executable, clone / "scripts/bootstrap.py"], cwd=clone)
        run([sys.executable, clone / "scripts/verify.py"], cwd=clone)
        final = run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=clone, capture=True)
        if final.stdout:
            raise ValueError("verification dirtied the fresh checkout")
    print(f"PASS: clean Git checkout {commit}, bootstrap and verify")


def main(command):
    parser = argparse.ArgumentParser(description=f"Official {command} entry point")
    if command == "fresh":
        parser.add_argument("--ref", default="HEAD")
    else:
        parser.add_argument("--venv", default=".venv")
    args = parser.parse_args()
    try:
        require_python()
        if command == "fresh":
            fresh(args.ref)
        else:
            environment = environment_path(args.venv)
            python = python_in(environment)
            if command == "bootstrap":
                bootstrap(environment)
            elif command == "test":
                test(python)
            elif command == "verify":
                verify(python)
        return 0
    except (OSError, ValueError, UnicodeError, subprocess.CalledProcessError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        if isinstance(error, subprocess.CalledProcessError):
            for output in (error.stdout, error.stderr):
                if output:
                    print(output.decode(errors="replace"), file=sys.stderr)
        return 2
