"""Small, packaged stdlib CLI scaffold and a strictly static checker."""
from __future__ import annotations

import importlib.resources
import keyword
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import tomllib

PYTHON_VERSION = "3.11.9"
REQUIRED = (
    ".python-version", ".gitattributes", ".editorconfig", ".gitignore",
    ".github/workflows/ci.yml", "pyproject.toml", "requirements-build.lock",
    "README.md", "LICENSE.example", "CONTRIBUTING.md", "SECURITY.md",
    "CODE_OF_CONDUCT.md", "scripts/engineering.py", "scripts/bootstrap.py",
    "scripts/test.py", "scripts/verify.py", "scripts/fresh.py", "tests/test_cli.py",
)
_WINDOWS_RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(10)),
                     *(f"lpt{i}" for i in range(10))}


def project_names(name: str) -> tuple[str, str]:
    """Use a conservative distribution name and a valid, non-keyword import name."""
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*(?:[-_][A-Za-z0-9]+)*", name) or len(name) > 64:
        raise ValueError("name must be 1-64 ASCII letters/digits with internal '-' or '_', starting with a letter")
    distribution = name.lower().replace("_", "-")
    package = distribution.replace("-", "_")
    if distribution in _WINDOWS_RESERVED or package in _WINDOWS_RESERVED:
        raise ValueError("name is reserved on Windows")
    if keyword.iskeyword(package) or package in sys.stdlib_module_names or package in {"pip", "setuptools", "wheel", "build", "canonrig"}:
        package = "project_" + package
    return distribution, package


def _safe_path(path: Path) -> Path:
    """Reject links/junctions in existing ancestors, including a dangling final link."""
    absolute = Path(os.path.abspath(path))
    for part in (absolute, *absolute.parents):
        if part.is_symlink() or (part.exists() and os.path.islink(part)):
            raise ValueError(f"symlink path is not allowed: {part}")
        # Python 3.11 has no Path.is_junction(). Windows junctions are reparse points.
        if os.name == "nt" and part.exists():
            import stat
            if part.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise ValueError(f"reparse point path is not allowed: {part}")
    return absolute


def _publish(staging: Path, target: Path) -> None:
    """Atomically publish without replacing even a concurrently created empty dir."""
    if os.name == "nt":
        os.rename(staging, target)  # Windows rename fails if the destination exists.
    elif sys.platform.startswith("linux"):
        import ctypes
        library = ctypes.CDLL(None, use_errno=True)
        rename = getattr(library, "renameat2", None)
        if rename is None:
            raise OSError("atomic no-replace rename is unavailable on this platform")
        rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
        rename.restype = ctypes.c_int
        if rename(-100, os.fsencode(staging), -100, os.fsencode(target), 1):
            code = ctypes.get_errno()
            raise OSError(code, os.strerror(code), str(target))
    else:
        raise OSError("engineering init supports atomic no-replace publication on Windows and Linux")


def init(destination: str | Path, name: str = "example-project") -> dict:
    distribution, package = project_names(name)
    raw = os.fspath(destination)
    if not raw or any(part in {".", ".."} for part in raw.replace("\\", "/").split("/")):
        raise ValueError("destination must name a new directory without '.' or '..' components")
    destination_name = Path(raw).name
    if (not destination_name or destination_name.rstrip(" .") != destination_name
            or destination_name.split(".")[0].lower() in _WINDOWS_RESERVED
            or any(ord(c) < 32 or c in '<>:"|?*' for c in destination_name)):
        raise ValueError("destination has an unsafe directory name")
    target = _safe_path(Path(raw))
    if target.exists():
        raise ValueError(f"destination already exists: {target}")
    if not target.parent.is_dir():
        raise ValueError(f"destination parent must already exist: {target.parent}")
    if target.name.rstrip(" .") != target.name or target.name.split(".")[0].lower() in _WINDOWS_RESERVED or any(c in target.name for c in '<>:"|?*'):
        raise ValueError("destination has an unsafe directory name")
    resources = importlib.resources.files("canonrig").joinpath("_templates", "engineering")
    replacements = {"@@DIST@@": distribution, "@@PACKAGE@@": package}
    staging = Path(tempfile.mkdtemp(prefix=".canonrig-init-", dir=target.parent))
    try:
        def copy_tree(source, relative=Path()):
            for entry in sorted(source.iterdir(), key=lambda item: item.name):
                if entry.name == "__pycache__" or entry.name.endswith((".pyc", ".pyo")):
                    continue
                output_name = entry.name
                for token, value in replacements.items():
                    output_name = output_name.replace(token, value)
                output = relative / output_name
                if entry.is_dir():
                    copy_tree(entry, output)
                else:
                    text = entry.read_text(encoding="utf-8")
                    for token, value in replacements.items():
                        text = text.replace(token, value)
                    path = staging / output
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))
        copy_tree(resources)
        result = check(staging)
        if result["errors"]:
            raise ValueError("invalid bundled engineering template: " + "; ".join(result["errors"]))
        _safe_path(target)
        if target.exists():
            raise ValueError(f"destination already exists: {target}")
        _publish(staging, target)
        return {"status": "PASS", "root": str(target), "name": distribution,
                "package": package, "warnings": result["warnings"]}
    finally:
        if staging.exists():
            shutil.rmtree(staging)


def check(root: str | Path) -> dict:
    """Inspect bytes/TOML only. Never import or execute the inspected project."""
    errors: list[str] = []
    warnings = ["LICENSE.example is an MIT example with YEAR/COPYRIGHT_HOLDER placeholders; confirm your license and copyright before publishing."]
    try:
        directory = _safe_path(Path(root))
        if not directory.is_dir():
            raise ValueError(f"project root is not a directory: {directory}")
        for relative in REQUIRED:
            path = _safe_path(directory / relative)
            if not path.is_file():
                errors.append(f"missing required file: {relative}")
        if errors:
            return {"status": "FAIL", "root": str(directory), "errors": errors, "warnings": warnings}
        if (directory / ".python-version").read_bytes() != b"3.11.9\n":
            errors.append(".python-version must be exactly 3.11.9 followed by LF")
        ci = (directory / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        if "python-version: '3.11.9'" not in ci or not all(platform in ci for platform in ("windows-2025", "ubuntu-24.04")):
            errors.append("CI must pin Python 3.11.9 and the ubuntu-24.04/windows-2025 runner images")
        config = tomllib.loads((directory / "pyproject.toml").read_text(encoding="utf-8"))
        project = config.get("project", {})
        distribution, package = project_names(project.get("name", ""))
        if project.get("requires-python") != "==3.11.9":
            errors.append("pyproject.toml requires-python must be ==3.11.9")
        if project.get("dependencies") != []:
            errors.append("project must have no runtime dependencies (stdlib scaffold)")
        if project.get("scripts", {}).get(distribution) != f"{package}.cli:main":
            errors.append("project CLI entry point does not match its safe package name")
        for relative in (f"src/{package}/__init__.py", f"src/{package}/__main__.py", f"src/{package}/cli.py"):
            if not _safe_path(directory / relative).is_file():
                errors.append(f"missing required file: {relative}")
        lock = (directory / "requirements-build.lock").read_text(encoding="utf-8")
        logical = lock.replace("\\\n", " ")
        locked = {}
        for line in logical.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            match = re.fullmatch(r"([A-Za-z0-9_.-]+)==([A-Za-z0-9_.+!-]+)(?:\s+--hash=sha256:[0-9a-f]{64})+", line)
            if not match:
                errors.append("requirements-build.lock must contain only exact pins with SHA256 hashes")
                continue
            locked[match[1].lower().replace("_", "-")] = match[2]
        build = config.get("build-system", {})
        if build.get("build-backend") != "setuptools.build_meta":
            errors.append("build backend must be setuptools.build_meta")
        if not {"setuptools", "wheel"}.issubset(locked):
            errors.append("requirements-build.lock must hash-pin setuptools and wheel")
        for requirement in build.get("requires", []):
            if requirement.count("==") != 1 or locked.get(requirement.split("==")[0]) != requirement.split("==")[-1]:
                errors.append(f"build requirement must match lock: {requirement}")
        expected_build = {f"setuptools=={locked.get('setuptools')}", f"wheel=={locked.get('wheel')}"}
        if set(build.get("requires", [])) != expected_build:
            errors.append("build-system.requires must contain exactly the locked setuptools and wheel requirements")
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        errors.append(str(exc))
    return {"status": "FAIL" if errors else "PASS", "root": str(root), "errors": errors, "warnings": warnings}
