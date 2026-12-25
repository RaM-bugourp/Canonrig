import json
from pathlib import Path
from .errors import CANONRIGError
from .util import ID_RE, STATUSES, ZONES, valid_relpath

TOP = {"schema_version","id","source","zones","required_files","required_sections","tasks","routes","status_expectations","forbidden_patterns","expected_mutations","claims_boundary"}
SOURCE = {"type","path","sha256"}
TASK = {"path","owner_marker","ac_marker"}
ROUTE = {"path","marker"}
STATUS = {"path","marker","expected"}

def _exact(obj, keys, label):
    if not isinstance(obj, dict) or set(obj) != keys:
        raise CANONRIGError(f"{label}: fields must be exactly {sorted(keys)}")

def load_manifest(path):
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as e:
        raise CANONRIGError(f"manifest unreadable: {e}") from e
    _exact(data, TOP, "manifest")
    if data["schema_version"] != "canonrig.case/v1" or not isinstance(data["id"], str) or not ID_RE.fullmatch(data["id"]):
        raise CANONRIGError("invalid schema_version or id")
    _exact(data["source"], SOURCE, "source")
    if data["source"]["type"] not in ("zip", "directory") or not valid_relpath(data["source"]["path"]):
        raise CANONRIGError("source must be a relative zip or directory path")
    digest = data["source"]["sha256"]
    if not isinstance(digest, str) or (digest and (len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest))):
        raise CANONRIGError("source sha256 must be lowercase hex or empty for generated directories")
    if data["zones"] != list(ZONES):
        raise CANONRIGError("zones must exactly match the versioned zone catalog")
    for p in data["required_files"]:
        if not valid_relpath(p): raise CANONRIGError(f"invalid required path: {p!r}")
    if not isinstance(data["required_sections"], dict): raise CANONRIGError("required_sections must be object")
    for p, sections in data["required_sections"].items():
        if not valid_relpath(p) or not isinstance(sections, list) or not sections or not all(isinstance(x,str) and x for x in sections): raise CANONRIGError("invalid required_sections")
    for item in data["tasks"]:
        _exact(item, TASK, "task")
        if not valid_relpath(item["path"]) or not item["owner_marker"] or not item["ac_marker"]: raise CANONRIGError("invalid task")
    for item in data["routes"]:
        _exact(item, ROUTE, "route")
        if not valid_relpath(item["path"]) or not item["marker"]: raise CANONRIGError("invalid route")
    for item in data["status_expectations"]:
        _exact(item, STATUS, "status expectation")
        if not valid_relpath(item["path"]) or item["expected"] not in STATUSES or not item["marker"]: raise CANONRIGError("invalid status expectation")
    for key in ("forbidden_patterns","expected_mutations"):
        if not isinstance(data[key], list) or not all(isinstance(x,str) and x for x in data[key]): raise CANONRIGError(f"invalid {key}")
    if not isinstance(data["claims_boundary"], str) or not data["claims_boundary"].strip(): raise CANONRIGError("claims_boundary required")
    data["_manifest_path"] = str(path.resolve())
    return data
