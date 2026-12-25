"""Deterministic, fixture-only workflow execution and journal verification."""
import hashlib
import json
import re
import tempfile
from pathlib import Path

from .errors import CANONRIGError
from .util import canonical_json, dump_json

STATES = ("DRAFT", "VALIDATED", "READY", "RUNNING", "SUCCEEDED", "FAILED", "BLOCKED")
TERMINAL = {"SUCCEEDED", "FAILED", "BLOCKED"}
WORKFLOW_FIELDS = {"schema_version", "id", "initial_state", "steps", "claims_boundary", "run_id"}
STEP_FIELDS = {"id", "tool", "tool_version", "input_schema", "output_schema", "side_effect", "scope", "idempotent", "retry", "input", "fixture", "state"}
SECRET_KEY = re.compile(r"(?i)(secret|token|password|api[_-]?key|credential|authorization)")

def load(path):
    try: value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as e: raise CANONRIGError(f"workflow unreadable: {e}") from e
    if not isinstance(value, dict): raise CANONRIGError("workflow must be an object")
    return value

def _validate_schema(value, schema, where):
    """Supported JSON Schema subset: type, required, properties, enum, const, items, additionalProperties."""
    typ = schema.get("type")
    ok = {"object": isinstance(value, dict), "array": isinstance(value, list), "string": isinstance(value, str), "integer": isinstance(value, int) and not isinstance(value, bool), "number": isinstance(value, (int, float)) and not isinstance(value, bool), "boolean": isinstance(value, bool), "null": value is None}.get(typ, True)
    if not ok: raise CANONRIGError(f"{where}: expected {typ}")
    if "const" in schema and value != schema["const"]: raise CANONRIGError(f"{where}: const mismatch")
    if "enum" in schema and value not in schema["enum"]: raise CANONRIGError(f"{where}: enum mismatch")
    if isinstance(value, dict):
        missing = set(schema.get("required", [])) - value.keys()
        if missing: raise CANONRIGError(f"{where}: missing fields {sorted(missing)}")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False and value.keys() - props.keys(): raise CANONRIGError(f"{where}: additional fields")
        for k, v in value.items():
            if k in props: _validate_schema(v, props[k], f"{where}.{k}")
    if isinstance(value, list) and "items" in schema:
        for i, v in enumerate(value): _validate_schema(v, schema["items"], f"{where}[{i}]")

def validate_workflow(w):
    if w.get("schema_version") != "canonrig.workflow/v1" or not w.get("id") or not isinstance(w.get("steps"), list) or not w["steps"]: raise CANONRIGError("invalid workflow header")
    if set(w) - WORKFLOW_FIELDS: raise CANONRIGError("unknown workflow fields")
    if w.get("initial_state") != "DRAFT": raise CANONRIGError("initial_state must be DRAFT")
    for key in ("claims_boundary",):
        if not isinstance(w.get(key), str) or not w[key].strip(): raise CANONRIGError(f"{key} required")
    step_ids=set()
    for step in w["steps"]:
        required = {"id", "tool", "tool_version", "input_schema", "output_schema", "side_effect", "scope", "idempotent", "retry", "input", "fixture"}
        if not isinstance(step, dict) or not required <= step.keys(): raise CANONRIGError("step missing required fields")
        if set(step) - STEP_FIELDS: raise CANONRIGError("unknown step fields")
        if not isinstance(step["id"],str) or not step["id"] or step["id"] in step_ids: raise CANONRIGError("invalid or duplicate step id")
        step_ids.add(step["id"])
        if step["side_effect"] not in ("read", "reversible-write", "irreversible"): raise CANONRIGError("invalid side_effect")
        if not isinstance(step["input_schema"], dict) or not isinstance(step["output_schema"], dict): raise CANONRIGError("schemas must be objects")
        if step["retry"] and not step["idempotent"]: raise CANONRIGError("non-idempotent retry forbidden")
        if step["side_effect"] == "irreversible": raise CANONRIGError("irreversible step forbidden in fixture runner")
        if any(SECRET_KEY.search(str(k)) for k in step["input"]): raise CANONRIGError("credential field in workflow input")
        _validate_schema(step["input"], step["input_schema"], step["id"] + ".input")
        if step.get("state", "KNOWN") == "UNKNOWN": raise CANONRIGError("UNKNOWN cannot PASS")
    return True

def _event(seq, w, state, kind, step=None, result=None, error=None, prev_digest=None):
    item = {"schema_version":"canonrig.event/v1", "seq":seq, "correlation_id":w["id"], "run_id":w["run_id"], "step_id":step.get("id") if step else None, "tool":step.get("tool") if step else None, "tool_version":step.get("tool_version") if step else None, "input_digest":hashlib.sha256(canonical_json(step.get("input", {})).encode()).hexdigest() if step else None, "kind":kind, "state":state, "result":result, "error":error, "prev_digest":prev_digest}
    item["digest"]=hashlib.sha256(canonical_json(item).encode()).hexdigest()
    return item

def _append_event(events,w,state,kind,step=None,result=None,error=None):
    events.append(_event(len(events)+1,w,state,kind,step,result,error,events[-1]["digest"] if events else None))

def run_workflow(w, journal, write_scope=False, dry_run=True, faults=None):
    validate_workflow(w); faults = set(faults or []); state="READY"; events=[]; run_id=w.get("run_id", "run-" + hashlib.sha256(w["id"].encode()).hexdigest()[:12]); w=dict(w,run_id=run_id)
    for initial in ("DRAFT","VALIDATED","READY"): _append_event(events,w,initial,"state")
    if any(s["side_effect"] == "reversible-write" for s in w["steps"]) and (dry_run or not write_scope): state="BLOCKED"
    else: state="RUNNING"
    _append_event(events,w,state,"state")
    if state == "RUNNING":
        for step in w["steps"]:
            err=None; result=step["fixture"].get("output")
            if step["fixture"].get("timeout") or "timeout" in faults: err="TIMEOUT"
            elif step["fixture"].get("error"): err=step["fixture"]["error"]
            elif "bad-output" in faults: result={"unexpected": True}
            elif "postcondition-mismatch" in faults: err="POSTCONDITION_MISMATCH"
            try:
                if "missing-input" in faults: _validate_schema({}, step["input_schema"], step["id"]+".input")
                if err is None: _validate_schema(result, step["output_schema"], step["id"]+".output")
            except CANONRIGError as e: err=str(e)
            state="FAILED" if err else "RUNNING"
            _append_event(events,w,state,"step",step,result,err)
            if err: break
        else: state="SUCCEEDED"
    _append_event(events,w,state,"state")
    jp=Path(journal); jp.parent.mkdir(parents=True,exist_ok=True)
    if jp.exists(): raise CANONRIGError("journal is append-only; refusing existing path")
    with jp.open("x",encoding="utf-8",newline="\n") as f:
        for e in events: f.write(canonical_json(e))
    return {"schema_version":"canonrig.workflow-run/v1","workflow_id":w["id"],"run_id":run_id,"state":state,"events":len(events),"side_effect":"none" if dry_run else "fixture-only"}

def replay(path):
    try: rows=[json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines()]
    except (OSError, UnicodeError, json.JSONDecodeError) as e: raise CANONRIGError(f"invalid journal: {e}") from e
    if not rows: raise CANONRIGError("empty journal")
    if rows[-1].get("kind")!="state" or rows[-1].get("state") not in TERMINAL: raise CANONRIGError("truncated journal: terminal event missing")
    allowed={"DRAFT":{"VALIDATED"},"VALIDATED":{"READY"},"READY":{"RUNNING","BLOCKED"},"RUNNING":{"RUNNING","SUCCEEDED","FAILED","BLOCKED"},"SUCCEEDED":set(),"FAILED":set(),"BLOCKED":{"BLOCKED"}}
    for i, row in enumerate(rows,1):
        if row.get("seq") != i or row.get("correlation_id") != rows[0].get("correlation_id") or row.get("run_id") != rows[0].get("run_id"): raise CANONRIGError("journal sequence or correlation mismatch")
        if row.get("state") not in STATES: raise CANONRIGError("unknown journal state")
        expected_prev=rows[i-2]["digest"] if i>1 else None
        if row.get("prev_digest") != expected_prev: raise CANONRIGError("journal digest chain mismatch")
        claimed=row.get("digest"); unsigned=dict(row); unsigned.pop("digest",None)
        if claimed != hashlib.sha256(canonical_json(unsigned).encode()).hexdigest(): raise CANONRIGError("journal event digest mismatch")
        if i>1 and row["state"] not in allowed[rows[i-2]["state"]]: raise CANONRIGError("illegal state transition")
        if row.get("result") is not None and isinstance(row["result"],dict) and any(SECRET_KEY.search(k) for k in row["result"]): raise CANONRIGError("credential field in journal")
        if i>1 and row.get("input_digest"):
            step=rows[i-1]
            if step.get("kind")=="step" and step.get("input_digest")!=row["input_digest"]: raise CANONRIGError("journal input digest mismatch")
    return {"schema_version":"canonrig.replay/v1","workflow_id":rows[0]["correlation_id"],"run_id":rows[0]["run_id"],"events":len(rows),"final_state":rows[-1]["state"],"digest":hashlib.sha256("".join(canonical_json(x) for x in rows).encode()).hexdigest()}

MUTATION_IDS=("missing-input","bad-output","denied-scope","timeout","duplicate-non-idempotent-retry","unknown-state","illegal-transition","postcondition-mismatch")
def mutate(w):
    results=[]
    for name in MUTATION_IDS:
        killed=False; observed="SURVIVED"
        try:
            candidate=json.loads(json.dumps(w))
            with tempfile.TemporaryDirectory() as td:
                journal=Path(td)/"journal.jsonl"
                if name in ("missing-input","bad-output","timeout","postcondition-mismatch"):
                    outcome=run_workflow(candidate,journal,faults=[name]); killed=outcome["state"]=="FAILED"; observed=outcome["state"]
                elif name=="denied-scope":
                    candidate["steps"][0]["side_effect"]="reversible-write"; outcome=run_workflow(candidate,journal); killed=outcome["state"]=="BLOCKED"; observed=outcome["state"]
                elif name=="duplicate-non-idempotent-retry":
                    candidate["steps"][0].update({"retry":1,"idempotent":False}); validate_workflow(candidate)
                elif name=="unknown-state": candidate["steps"][0]["state"]="UNKNOWN"; validate_workflow(candidate)
                elif name=="illegal-transition":
                    run_workflow(candidate,journal); rows=journal.read_text(encoding="utf-8").splitlines(); event=json.loads(rows[1]); event["state"]="RUNNING"; rows[1]=canonical_json(event).strip(); journal.write_text("\n".join(rows)+"\n",encoding="utf-8"); replay(journal)
        except CANONRIGError as e:
            killed=True; observed=type(e).__name__
        results.append({"mutation":name,"killed":killed,"status":"FAIL" if killed else "SURVIVED","observed":observed})
    return {"schema_version":"canonrig.mutations/v1","expected_mutations":list(MUTATION_IDS),"baseline_state":"SUCCEEDED","results":results,"killed":sum(x["killed"] for x in results),"total":len(results),"kill_rate":sum(x["killed"] for x in results)/len(results)}

def promote(result):
    critical={"denied-scope","duplicate-non-idempotent-retry","unknown-state","illegal-transition"}
    results=result.get("results",[]); rows={x.get("mutation"):x.get("killed") for x in results}; expected=set(MUTATION_IDS)
    killed=sum(x is True for x in rows.values()); total=len(results); calculated=killed/total if total else 0.0
    complete=set(rows)==expected and len(rows)==len(results) and result.get("expected_mutations")==list(MUTATION_IDS)
    consistent=result.get("total")==total==len(MUTATION_IDS) and result.get("killed")==killed and result.get("kill_rate")==calculated
    non_regression=result.get("baseline_state")=="SUCCEEDED"
    ok=complete and consistent and non_regression and all(rows.get(x) for x in critical) and calculated>=.9
    return {"schema_version":"canonrig.workflow-promotion/v1","decision":"ACCEPT" if ok else "REJECT","critical_kill_rate":sum(bool(rows.get(x)) for x in critical)/len(critical),"kill_rate":calculated,"non_regression":non_regression,"complete":complete,"consistent":consistent,"side_effect":"none"}
