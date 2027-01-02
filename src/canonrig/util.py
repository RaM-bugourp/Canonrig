import hashlib
import json
import os
import re
import tempfile
import unicodedata
from pathlib import Path, PurePosixPath

STATUSES = ("PASS", "FAIL", "BLOCKED", "NOT-RUN", "UNKNOWN")
ZONES = ("bootstrap", "planning", "routing", "ownership", "tasks", "evidence", "memory", "portability/recovery", "security")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,63}$")

def canonical_json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"

def strict_json_loads(text):
    def reject_constant(value):
        raise ValueError(f"invalid JSON constant: {value}")
    return json.loads(text, parse_constant=reject_constant)

def dump_json(path, value):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(canonical_json(value), encoding="utf-8", newline="\n")

def write_text_new(path, text):
    """Atomically create a text file without replacing an existing path."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=target.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, target)
        except FileExistsError as exc:
            raise ValueError(f"output already exists: {target}") from exc
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass

def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()

def sha256_file(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def valid_relpath(value):
    """Accept only literal relative paths with the same meaning on Windows/Linux."""
    if not isinstance(value, str) or not value or "\\" in value:
        return False
    reserved = {"con", "prn", "aux", "nul", "conin$", "conout$"}
    reserved.update(f"{prefix}{number}" for prefix in ("com", "lpt") for number in "123456789¹²³")
    # Validate the original segments before pathlib can collapse '.' or '//'.
    for part in value.split("/"):
        if part in ("", ".", "..") or part.endswith((" ", ".")):
            return False
        if any(c in '<>:"|?*' or ord(c) < 32 or ord(c) == 127 for c in part):
            return False
        if any(0xD800 <= ord(c) <= 0xDFFF for c in part):
            return False
        if part.split(".", 1)[0].rstrip(" ").casefold() in reserved:
            return False
    return True


def portable_path_key(value):
    """Comparison key only; never rewrite a manifest name or hashed bytes."""
    return unicodedata.normalize("NFC", value).casefold()

def markdown_sections(text):
    return {m.group(1).strip().casefold() for m in re.finditer(r"^#{1,6}\s+(.+?)\s*$", text, re.MULTILINE)}
