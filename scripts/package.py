#!/usr/bin/env python3
"""Build a deterministic source ZIP; --check also installs and verifies its extraction."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import traceback
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bootstrap import ROOT, configure_temp, require_python, run, venv_python, write_json

INCLUDE = (".github", ".workbench", "cases", "docs", "policy", "schemas", "scripts", "src", "tests", "templates", "examples")
BASE_FILES = ("README.md", "pyproject.toml", ".python-version", ".gitignore", ".gitattributes", ".editorconfig", "LICENSE", "LICENSE.md", "LICENSE.txt", "NOTICE", "NOTICE.md", "CHANGELOG.md", "CONTRIBUTING.md", "CODE_OF_CONDUCT.md", "SECURITY.md", "SUPPORT.md", "MANIFEST.in")
EXCLUDE = {"__pycache__", ".pytest_cache", ".venv", "venv", "build", "dist", ".git", "node_modules"}
TEXT_SUFFIXES = {".py", ".md", ".json", ".jsonl", ".toml", ".yml", ".yaml", ".txt", ".lock", ".sh", ".ps1", ".cfg", ".ini", ".xml", ".example", ".snippet"}
MANIFEST = "PACKAGE-SHA256SUMS.txt"


def normalized_bytes(path):
    """UTF-8 source text uses LF without BOM; archives and all other binaries stay exact."""
    data = path.read_bytes()
    # These fixtures carry raw-byte digests or historical evidence. Never normalize.
    if any(part in {".workbench", "examples", "cases", "vendor", "vendored", "frozen"} for part in path.parts):
        return data
    if path.suffix.lower() in TEXT_SUFFIXES or path.name.startswith(".") or path.name in {"LICENSE", "NOTICE"}:
        try:
            return data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(f"expected UTF-8 source text: {path}") from exc
    return data


def payload(root=ROOT):
    root = Path(root)
    selected = set()
    for top in INCLUDE:
        if (root / top).exists():
            for p in (root / top).rglob("*"):
                parts = p.relative_to(root).parts
                if any(x in EXCLUDE or x.endswith(".egg-info") for x in parts) or p.suffix in {".pyc", ".pyo"}:
                    continue
                if p.is_symlink():
                    raise ValueError(f"symlink forbidden in source package: {p}")
                if p.is_file():
                    selected.add(p)
    selected.update(root / name for name in BASE_FILES if (root / name).is_file())
    selected.update(root.glob("requirements*.lock"))
    return sorted(selected, key=lambda p: p.relative_to(root).as_posix())


def archive_bytes(root=ROOT):
    root = Path(root)
    records = {p.relative_to(root).as_posix(): normalized_bytes(p) for p in payload(root)}
    records[MANIFEST] = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in sorted(records.items())).encode("utf-8")
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as archive:
        archive.comment = b""
        for name, data in sorted(records.items()):
            info = zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.create_version = 20
            info.extract_version = 20
            info.compress_type = zipfile.ZIP_STORED
            info.external_attr = 0o100644 << 16
            info.internal_attr = 0
            info.extra = b""
            info.comment = b""
            archive.writestr(info, data)
    return output.getvalue()


def check_archive(target, output):
    with tempfile.TemporaryDirectory(prefix="canonrig-package-", dir=configure_temp()) as td:
        checkout = Path(td) / "source"
        with zipfile.ZipFile(target) as archive:
            archive.extractall(checkout)
        manifest = (checkout / MANIFEST).read_text(encoding="utf-8")
        count = 0
        for line in manifest.splitlines():
            digest, name = line.split("  ", 1)
            path = (checkout / name).resolve()
            if not path.is_relative_to(checkout.resolve()) or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise RuntimeError(f"internal manifest mismatch: {name}")
            count += 1
        run([sys.executable, "-I", checkout / "scripts/bootstrap.py"], cwd=checkout, log=output / "extracted-bootstrap.log")
        python = venv_python(checkout / ".venv")
        run([python, "-I", checkout / "scripts/verify.py", "--output", checkout / ".venv/artifacts/verify"], cwd=checkout, log=output / "extracted-verify.log")
        verification = json.loads((checkout / ".venv/artifacts/verify/summary.json").read_text(encoding="utf-8"))
        write_json(output / "extracted-acceptance.json", verification)
        # Building and accepting the package must leave every shipped byte untouched.
        for line in manifest.splitlines():
            digest, name = line.split("  ", 1)
            if hashlib.sha256((checkout / name).read_bytes()).hexdigest() != digest:
                raise RuntimeError(f"extracted source changed: {name}")
        if archive_bytes(checkout) != target.read_bytes():
            raise RuntimeError("extracted source did not reproduce the original ZIP")
        return {"status": "PASS", "manifest_files": count, "tests": verification["tests"], "source_unchanged": True, "repacked_identical": True}


def build(output=None, check=False):
    require_python()
    output = Path(output or ROOT / ".venv/artifacts/package").resolve()
    forbidden = (*INCLUDE, "release", ".git")
    if output == ROOT or any(output == ROOT / name or (ROOT / name) in output.parents for name in forbidden):
        raise ValueError("use a dedicated artifact directory outside source and historical release records")
    output.mkdir(parents=True, exist_ok=True)
    summary = {"status": "FAIL", "stage": "archive", "compression": "ZIP_STORED", "text_policy": "UTF-8 without BOM and LF for source text; frozen/vendor/examples/cases/.workbench bytes preserved", "create_system": 3}
    try:
        first = archive_bytes()
        second = archive_bytes()
        if first != second:
            raise RuntimeError("consecutive package builds differ")
        version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
        target = output / f"canonrig-{version}.zip"
        target.write_bytes(first)
        digest = hashlib.sha256(first).hexdigest()
        (output / "SHA256SUMS.txt").write_text(f"{digest}  {target.name}\n", encoding="ascii", newline="\n")
        summary.update(sha256=digest, archive=target.name, size=len(first), twice_identical=True)
        if check:
            summary["stage"] = "extracted-install-acceptance"
            summary["extracted"] = check_archive(target, output)
        else:
            summary["extracted"] = {"status": "NOT-RUN", "reason": "use --check for fresh extraction, installation and acceptance"}
        summary.update(status="PASS", stage="complete")
        print(json.dumps(summary, sort_keys=True), flush=True)
        return target
    except Exception as exc:
        summary["error"] = str(exc)
        print(f"PACKAGE FAIL [{summary['stage']}]: {exc}", file=sys.stderr)
        raise
    finally:
        write_json(output / "summary.json", summary)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        build(args.output, args.check)
        return 0
    except Exception:
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
