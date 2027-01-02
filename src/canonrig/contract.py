"""Strict offline tool-contract loading and validation."""
import hashlib
import json
from pathlib import Path, PurePosixPath

from .errors import CANONRIGError
from .util import canonical_json, strict_json_loads

CONTRACT_FIELDS = {"schema_version", "server", "tool", "input_schema", "output_schema", "side_effect", "scope", "timeout_ms", "retry", "idempotent", "preconditions", "postconditions", "redaction", "authorization", "claims_boundary"}
PREDICATE_FIELDS = {"path", "operator", "value"}

def digest(value):
    return hashlib.sha256(canonical_json(value).encode()).hexdigest()

def _nonempty(value, where):
    if not isinstance(value, str) or not value.strip():
        raise CANONRIGError(f"{where} must be a non-empty string")

def validate_contract(contract, validate_schema):
    if not isinstance(contract, dict) or set(contract) != CONTRACT_FIELDS:
        raise CANONRIGError("invalid tool contract fields")
    if contract["schema_version"] != "canonrig.tool-contract/v1":
        raise CANONRIGError("unsupported tool contract schema")
    for name in ("server", "tool"):
        item = contract[name]
        if not isinstance(item, dict) or set(item) != {"id", "version"}:
            raise CANONRIGError(f"invalid contract {name}")
        _nonempty(item["id"], f"{name}.id"); _nonempty(item["version"], f"{name}.version")
    validate_schema(contract["input_schema"], "contract.input_schema")
    validate_schema(contract["output_schema"], "contract.output_schema")
    if contract["side_effect"] not in ("read", "reversible-write", "irreversible"):
        raise CANONRIGError("invalid contract side_effect")
    if not isinstance(contract["scope"], list) or not contract["scope"] or any(not isinstance(x, str) or not x.strip() for x in contract["scope"]):
        raise CANONRIGError("contract scope must be non-empty strings")
    if not isinstance(contract["timeout_ms"], int) or isinstance(contract["timeout_ms"], bool) or contract["timeout_ms"] <= 0:
        raise CANONRIGError("contract timeout_ms must be positive integer")
    retry = contract["retry"]
    if not isinstance(retry, dict) or set(retry) != {"attempts"} or not isinstance(retry["attempts"], int) or isinstance(retry["attempts"], bool) or retry["attempts"] < 0:
        raise CANONRIGError("invalid contract retry")
    if not isinstance(contract["idempotent"], bool):
        raise CANONRIGError("contract idempotent must be boolean")
    if retry["attempts"] and not contract["idempotent"]:
        raise CANONRIGError("non-idempotent retry forbidden")
    for field in ("preconditions", "postconditions"):
        predicates = contract[field]
        if not isinstance(predicates, list): raise CANONRIGError(f"{field} must be an array")
        for predicate in predicates:
            if not isinstance(predicate, dict) or not set(predicate) <= PREDICATE_FIELDS or not {"path", "operator"} <= set(predicate):
                raise CANONRIGError(f"invalid {field} predicate")
            _nonempty(predicate["path"], f"{field}.path")
            if predicate["operator"] not in ("exists", "equals"): raise CANONRIGError("unsupported predicate operator")
            if predicate["operator"] == "equals" and "value" not in predicate: raise CANONRIGError("equals predicate requires value")
            if predicate["operator"] == "exists" and "value" in predicate and not isinstance(predicate["value"], bool): raise CANONRIGError("exists value must be boolean")
    if not isinstance(contract["redaction"], list) or any(not isinstance(x, str) or not x.strip() for x in contract["redaction"]): raise CANONRIGError("invalid redaction")
    auth = contract["authorization"]
    if not isinstance(auth, dict) or set(auth) != {"required", "permission"} or not isinstance(auth["required"], bool): raise CANONRIGError("invalid authorization")
    _nonempty(auth["permission"], "authorization.permission")
    _nonempty(contract["claims_boundary"], "claims_boundary")
    return True

def resolve_contract(workflow_path, contract_ref, expected_digest, contracts_root, validate_schema):
    if not isinstance(contract_ref, str) or not contract_ref or "\\" in contract_ref:
        raise CANONRIGError("contract_ref must be a canonical relative POSIX path")
    pure = PurePosixPath(contract_ref)
    if pure.is_absolute() or any(part in ("", ".", "..") for part in pure.parts) or pure.as_posix() != contract_ref:
        raise CANONRIGError("unsafe contract_ref")
    if not isinstance(expected_digest, str) or len(expected_digest) != 64 or any(c not in "0123456789abcdef" for c in expected_digest):
        raise CANONRIGError("invalid contract_digest")
    case_root = Path(workflow_path).resolve().parent
    roots = [case_root]
    if contracts_root is not None: roots.append(Path(contracts_root).resolve())
    candidates = [root.joinpath(*pure.parts) for root in roots]
    target = next((p for p in candidates if p.exists()), candidates[0])
    root = roots[candidates.index(target)]
    current = root
    for part in pure.parts:
        current = current / part
        if current.is_symlink(): raise CANONRIGError("contract_ref symlink forbidden")
    resolved = target.resolve()
    try: resolved.relative_to(root)
    except ValueError as exc: raise CANONRIGError("contract_ref escapes allowed root") from exc
    if not resolved.is_file(): raise CANONRIGError("contract unreadable")
    try:
        raw = resolved.read_bytes()
        contract = strict_json_loads(raw.decode("utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc: raise CANONRIGError("contract unreadable") from exc
    validate_contract(contract, validate_schema)
    actual = hashlib.sha256(raw).hexdigest()
    if actual != expected_digest: raise CANONRIGError("contract digest mismatch")
    return contract, actual
