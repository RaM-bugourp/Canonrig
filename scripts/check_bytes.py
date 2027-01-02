#!/usr/bin/env python3
"""Read-only UTF-8/LF and portable-name checks for Git tracked source files.

Frozen fixtures and historical JSON/evidence are deliberately byte-preserved.
Git mode selects indexed source paths; archives use a bounded source-root walk.
No normalization, staging, or writes are performed.
"""
from __future__ import annotations

import argparse
from pathlib import Path, PurePosixPath
import subprocess
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
SOURCE_SUFFIXES = frozenset({".py", ".md", ".toml", ".yml", ".yaml", ".sh", ".ps1", ".txt", ".ini", ".cfg", ".json", ".example", ".snippet"})
ROOT_FILES = frozenset({"LICENSE", "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md", "README.md", ".gitattributes", ".editorconfig", ".gitignore", "pyproject.toml", "sitecustomize.py"})
SOURCE_ROOTS = frozenset({"src", "scripts", "tests", "docs", "templates", "schemas", "policy", "requirements", ".github"})
# These may be hashed as raw bytes. Historical generated examples are not source.
PRESERVED_PARTS = frozenset({"frozen", "vendor", "vendored"})
RESERVED = frozenset({"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))})


def is_candidate(name: str) -> bool:
    p = PurePosixPath(name)
    if any(part.casefold() in PRESERVED_PARTS for part in p.parts):
        return False
    if name == ".python-version" or (len(p.parts) == 1 and p.match("requirements-*.lock")):
        return True
    return name in ROOT_FILES or (len(p.parts) > 1 and p.parts[0] in SOURCE_ROOTS
                                 and (p.suffix.lower() in SOURCE_SUFFIXES or p.name in ROOT_FILES or p.name == ".python-version"))


def path_errors(names: list[str]) -> list[str]:
    """Check all tracked names, including binary/frozen inputs and directories."""
    errors = []
    seen: dict[str, str] = {}
    for name in sorted(names):
        p = PurePosixPath(name)
        if p.is_absolute() or "\\" in name or any(x in {".", ".."} for x in name.split("/")):
            errors.append(f"{name}: nonportable path")
        for i, part in enumerate(p.parts, 1):
            prefix = "/".join(p.parts[:i])
            key = unicodedata.normalize("NFC", prefix).casefold()
            if key in seen and seen[key] != prefix:
                errors.append(f"{prefix}: case/Unicode collision with {seen[key]}")
            seen[key] = prefix
            if (part.endswith((" ", ".")) or any(c in '<>:"|?*' or ord(c) < 32 for c in part)
                    or part.split(".")[0].casefold() in RESERVED):
                errors.append(f"{prefix}: Windows-incompatible name")
    return sorted(set(errors))


def tracked_names(root: Path, include_untracked: bool = False) -> list[str]:
    command = ["git", "-C", str(root), "ls-files", "-z", "--cached"]
    if include_untracked:
        command += ["--others", "--exclude-standard"]
    cp = subprocess.run(command, capture_output=True, check=True)
    return sorted(set(x.decode("utf-8", errors="strict") for x in cp.stdout.split(b"\0") if x))


def manifest_names(path: Path) -> list[str]:
    """Read standard sha256sum rows without trusting paths as filesystem input."""
    import re
    names = []
    for number, row in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        match = re.fullmatch(r"[0-9a-fA-F]{64} [ *](.+)", row)
        if not match:
            raise ValueError(f"invalid SHA256 manifest row {number}")
        name = match.group(1)
        p = PurePosixPath(name)
        if p.is_absolute() or "\\" in name or any(part in {"", ".", ".."} for part in name.split("/")) or ":" in name:
            raise ValueError(f"unsafe manifest path on row {number}")
        names.append(name)
    if not names or len(names) != len(set(names)):
        raise ValueError("empty or duplicate-path SHA256 manifest")
    return sorted(names)


def archive_names(root: Path) -> list[str]:
    """Bounded source-only fallback for a source ZIP with no Git metadata."""
    root_names = set(ROOT_FILES) | {".python-version"} | {p.name for p in root.glob("requirements-*.lock")}
    names = [name for name in sorted(root_names) if (root / name).is_file()]
    for folder in sorted(SOURCE_ROOTS):
        base = root / folder
        if base.is_symlink():
            raise ValueError(f"source root is a symlink: {folder}")
        if not base.is_dir():
            continue
        pending = [base]
        while pending:
            directory = pending.pop()
            for p in sorted(directory.iterdir()):
                if p.name in {"__pycache__", ".venv", "artifacts", ".git"}:
                    continue
                if p.is_symlink() or p.is_file():
                    names.append(p.relative_to(root).as_posix())
                elif p.is_dir() and p.name.casefold() not in PRESERVED_PARTS:
                    pending.append(p)
                if len(names) + len(pending) > 20000:
                    raise ValueError("source archive exceeds 20000 path limit")
    return sorted(set(names))


def check(root: Path, names: list[str]) -> tuple[list[str], int]:
    errors = path_errors(names)
    checked = 0
    for name in names:
        if not is_candidate(name):
            continue
        p = root / name
        if p.is_symlink():
            errors.append(f"{name}: source symlink is not allowed")
            continue
        try:
            raw = p.read_bytes()
        except OSError as exc:
            errors.append(f"{name}: cannot read tracked source ({exc.__class__.__name__})")
            continue
        checked += 1
        if raw.startswith(b"\xef\xbb\xbf"):
            errors.append(f"{name}: UTF-8 BOM")
        try:
            raw.decode("utf-8", errors="strict")
        except UnicodeDecodeError:
            errors.append(f"{name}: invalid UTF-8")
        if b"\r" in raw:
            errors.append(f"{name}: CR/CRLF; source must use LF")
    return errors, checked


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Git checkout to inspect (default: this repository)")
    parser.add_argument("--manifest", type=Path, help="SHA256SUMS payload manifest for an extracted source archive")
    parser.add_argument("--include-untracked", action="store_true", help="also inspect nonignored candidate files during development")
    args = parser.parse_args(argv)
    try:
        if args.manifest:
            names = manifest_names(args.manifest)
        elif (args.root / ".git").exists():
            names = tracked_names(args.root, args.include_untracked)
        else:
            names = archive_names(args.root)
        if not names:
            raise ValueError("no source paths to inspect")
        errors, checked = check(args.root, names)
    except (OSError, UnicodeError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"byte policy: cannot inspect tracked source: {exc}", file=sys.stderr)
        return 2
    for error in errors:
        print(error, file=sys.stderr)
    print(f"byte policy: {checked} tracked source files checked; {len(errors)} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
