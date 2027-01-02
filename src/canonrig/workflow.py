"""Deterministic sequential workflow runner with offline adapters."""
import hashlib, json, math, re, tempfile
from pathlib import Path
from .adapter import AdapterResult, FixtureAdapter, ShadowAdapter, value_digest
from .contract import digest as contract_hash, resolve_contract
from .errors import CANONRIGError
from .util import canonical_json, strict_json_loads

STATES=("DRAFT","VALIDATED","READY","RUNNING","SUCCEEDED","FAILED","BLOCKED"); TERMINAL=set(STATES[-3:])
WORKFLOW_FIELDS={"schema_version","id","initial_state","steps","claims_boundary","run_id"}
STEP_FIELDS={"id","contract_ref","contract_digest","input","fixture","state"}
SECRET_KEY=re.compile(r"(?i)(secret|token|password|api[_-]?key|credential|authorization)")
SECRET_VALUE=re.compile(r"(?i)(?:-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\bBearer\s+[A-Za-z0-9._~+/-]+=*|\b(?:api[_-]?key|access[_-]?token|secret|password)\s*[:=]\s*\S+)")
SCHEMA_KEYS={"type","required","properties","enum","const","items","additionalProperties"}; SCHEMA_TYPES={"object","array","string","integer","number","boolean","null"}

def _contains_secret(v):
    if isinstance(v,dict): return any(SECRET_KEY.search(str(k)) or _contains_secret(x) for k,x in v.items())
    if isinstance(v,list): return any(_contains_secret(x) for x in v)
    return isinstance(v,str) and bool(SECRET_VALUE.search(v))

def _validate_schema_definition(s,where):
    if not isinstance(s,dict): raise CANONRIGError(f"{where}: schema must be an object")
    if set(s)-SCHEMA_KEYS: raise CANONRIGError(f"{where}: unsupported schema keyword")
    if "type" in s and (not isinstance(s["type"],str) or s["type"] not in SCHEMA_TYPES): raise CANONRIGError(f"{where}: unsupported schema type")
    if "required" in s and (not isinstance(s["required"],list) or any(not isinstance(x,str) for x in s["required"]) or len(set(s["required"]))!=len(s["required"])): raise CANONRIGError(f"{where}: invalid required")
    if "properties" in s:
        if not isinstance(s["properties"],dict): raise CANONRIGError(f"{where}: invalid properties")
        for k,v in s["properties"].items(): _validate_schema_definition(v,f"{where}.{k}")
    if "enum" in s and (not isinstance(s["enum"],list) or not s["enum"]): raise CANONRIGError(f"{where}: invalid enum")
    if "items" in s: _validate_schema_definition(s["items"],where+".items")
    if "additionalProperties" in s and not isinstance(s["additionalProperties"],bool): raise CANONRIGError(f"{where}: invalid additionalProperties")

def _validate_schema(v,s,where):
    _validate_schema_definition(s,where); typ=s.get("type")
    ok={"object":isinstance(v,dict),"array":isinstance(v,list),"string":isinstance(v,str),"integer":isinstance(v,int) and not isinstance(v,bool),"number":isinstance(v,(int,float)) and not isinstance(v,bool),"boolean":isinstance(v,bool),"null":v is None}.get(typ,True)
    if not ok or typ=="number" and not math.isfinite(v): raise CANONRIGError(f"{where}: expected {typ}")
    same=lambda a,b:type(a) is type(b) and a==b
    if "const" in s and not same(v,s["const"]): raise CANONRIGError(f"{where}: const mismatch")
    if "enum" in s and not any(same(v,x) for x in s["enum"]): raise CANONRIGError(f"{where}: enum mismatch")
    if isinstance(v,dict):
        if set(s.get("required",[]))-v.keys(): raise CANONRIGError(f"{where}: missing fields")
        props=s.get("properties",{})
        if s.get("additionalProperties") is False and v.keys()-props.keys(): raise CANONRIGError(f"{where}: additional fields")
        for k,x in v.items():
            if k in props:_validate_schema(x,props[k],f"{where}.{k}")
    if isinstance(v,list) and "items" in s:
        for i,x in enumerate(v):_validate_schema(x,s["items"],f"{where}[{i}]")

class Workflow(dict):
    pass
def load(path):
    try:v=strict_json_loads(Path(path).read_text(encoding="utf-8"))
    except (OSError,UnicodeError,json.JSONDecodeError,ValueError) as e:raise CANONRIGError(f"workflow unreadable: {e}") from e
    if not isinstance(v,dict):raise CANONRIGError("workflow must be an object")
    w=Workflow(v);w.case_path=Path(path);return w

def _contexts(w,contracts_root=None):
    path=getattr(w,"case_path",None)
    if path is None: raise CANONRIGError("workflow case path required for contract_ref")
    return [(*resolve_contract(path,s["contract_ref"],s["contract_digest"],contracts_root,_validate_schema_definition),s) for s in w["steps"]]

def validate_workflow(w,contracts_root=None):
    if not isinstance(w,dict) or set(w)-WORKFLOW_FIELDS or w.get("schema_version")!="canonrig.workflow/v1" or w.get("initial_state")!="DRAFT" or not isinstance(w.get("id"),str) or not w["id"].strip() or not isinstance(w.get("claims_boundary"),str) or not w["claims_boundary"].strip() or not isinstance(w.get("steps"),list) or not w["steps"]:raise CANONRIGError("invalid workflow header")
    ids=set()
    for s in w["steps"]:
        if not isinstance(s,dict) or set(s)!=(STEP_FIELDS if "state" in s else STEP_FIELDS-{"state"}):raise CANONRIGError("invalid workflow step fields")
        if not isinstance(s["id"],str) or not s["id"].strip() or s["id"] in ids:raise CANONRIGError("invalid or duplicate step id")
        ids.add(s["id"])
        if not isinstance(s["input"],dict) or not isinstance(s["fixture"],dict):raise CANONRIGError("input and fixture must be objects")
        if _contains_secret(s["input"]) or _contains_secret(s["fixture"]):raise CANONRIGError("credential-shaped value in workflow")
        if s.get("state","KNOWN") not in ("KNOWN","UNKNOWN") or s.get("state")=="UNKNOWN":raise CANONRIGError("UNKNOWN cannot PASS")
    contexts=_contexts(w,contracts_root)
    for contract,_,s in contexts:
        if contract["side_effect"]=="irreversible":raise CANONRIGError("irreversible contract forbidden")
        _validate_schema(s["input"],contract["input_schema"],s["id"]+".input")
    return True

def _predicate(root,p):
    cur=root; found=True
    for part in p["path"].split("."):
        if not isinstance(cur,dict) or part not in cur:found=False;break
        cur=cur[part]
    return found==(p.get("value",True)) if p["operator"]=="exists" else found and type(cur) is type(p["value"]) and cur==p["value"]

def _event(seq,w,state,kind,ctx=None,result=None,prev=None,key_digest=None):
    contract,cd,step,adapter=(ctx or (None,None,None,None)); wf_digest=value_digest({k:v for k,v in w.items() if k!="run_id"})
    item={"schema_version":"canonrig.event/v1","seq":seq,"correlation_id":w["id"],"run_id":w["run_id"],"workflow_digest":wf_digest,"contract_digest":cd,"adapter_id":adapter.adapter_id if adapter else None,"adapter_version":adapter.adapter_version if adapter else None,"step_id":step["id"] if step else None,"tool":contract["tool"]["id"] if contract else None,"tool_version":contract["tool"]["version"] if contract else None,"input_digest":value_digest(step["input"]) if step else None,"request_digest":result.request_digest if result else None,"response_digest":result.response_digest if result else None,"idempotency_key_digest":key_digest if step else None,"kind":kind,"state":state,"result":result.output if result else None,"error_code":result.error_code if result else None,"error_detail":result.error_detail if result else None,"prev_digest":prev}
    item["digest"]=value_digest(item);return item

def run_workflow(w,journal,write_scope=False,dry_run=True,faults=None,contracts_root=None,adapter="fixture",idempotency_key=None):
    validate_workflow(w,contracts_root);contexts=[];adapter_obj=FixtureAdapter() if adapter=="fixture" else ShadowAdapter() if adapter=="shadow" else None
    if adapter_obj is None:raise CANONRIGError("unknown adapter")
    for contract,cd,step in _contexts(w,contracts_root):contexts.append((contract,cd,step,adapter_obj))
    run_id=w.get("run_id","run-"+hashlib.sha256(w["id"].encode()).hexdigest()[:12]);case_path=getattr(w,"case_path",None);w=Workflow(w);w.case_path=case_path;w["run_id"]=run_id
    events=[]
    def add(state,kind,ctx=None,res=None,key=None):events.append(_event(len(events)+1,w,state,kind,ctx,res,events[-1]["digest"] if events else None,key))
    for x in ("DRAFT","VALIDATED","READY"):add(x,"state")
    faults=set(faults or ())
    blocked="denied-scope" in faults or any(c[0]["side_effect"]=="reversible-write" and (dry_run or not write_scope) for c in contexts)
    state="BLOCKED" if blocked else "RUNNING";add(state,"state")
    results=[]
    if blocked:
        for contract,cd,step,ad in contexts:
            if contract["side_effect"]=="reversible-write":
                results.append(AdapterResult("BLOCKED",None,"SCOPE_DENIED","write scope and no-dry-run are required",value_digest(step["input"]),None,ad.adapter_id,ad.adapter_version).json())
    if not blocked:
        for contract,cd,step,ad in contexts:
            code=detail=None;output=None;request=step["input"];key_digest=None
            injected={
                "missing-input":("INPUT_INVALID","injected missing input"),
                "duplicate-non-idempotent-retry":("IDEMPOTENCY_REQUIRED","injected duplicate retry"),
                "unknown-state":("CONTRACT_MISMATCH","injected unknown state"),
                "illegal-transition":("CONTRACT_MISMATCH","injected illegal transition"),
            }
            if faults.intersection(injected):
                code,detail=next(injected[x] for x in injected if x in faults)
            if contract["side_effect"]=="reversible-write":
                if not contract["idempotent"] or not isinstance(idempotency_key,str) or not idempotency_key:code,detail="IDEMPOTENCY_REQUIRED","reversible write requires idempotent contract and key"
                else:key_digest=hashlib.sha256(idempotency_key.encode()).hexdigest()
            if code is None and not all(_predicate(request,p) for p in contract["preconditions"]):code,detail="PRECONDITION_FAILED","precondition did not hold"
            try:
                if code is None:
                    request=ad.prepare(step,contract);_validate_schema(request,contract["input_schema"],step["id"]+".input")
                    output,code,detail=ad.execute(request,step["fixture"],contract)
                    if "timeout" in faults:code,detail="TIMEOUT","injected timeout"
                    if "bad-output" in faults:output={"unexpected":True}
                    if code is None:_validate_schema(output,contract["output_schema"],step["id"]+".output")
                    if code is None and (faults and "postcondition-mismatch" in faults or not all(_predicate(output,p) for p in contract["postconditions"])):code,detail="POSTCONDITION_FAILED","postcondition did not hold"
                    if code is None: code=ad.verify(request,output,step["fixture"],contract);detail="shadow fixture mismatch" if code else None
            except CANONRIGError as exc:
                code="SHADOW_MISMATCH" if str(exc)=="SHADOW_MISMATCH" else "INPUT_INVALID" if "input" in str(exc) else "OUTPUT_INVALID";detail="adapter validation failed"
            res=AdapterResult("FAILED" if code else "SUCCEEDED",output,code,detail,value_digest(request),value_digest(output) if output is not None else None,ad.adapter_id,ad.adapter_version);results.append(res.json());state="FAILED" if code else "RUNNING";add(state,"step",(contract,cd,step,ad),res,key_digest)
            if code:break
        else:state="SUCCEEDED"
    add(state,"state")
    jp=Path(journal);jp.parent.mkdir(parents=True,exist_ok=True)
    if jp.exists():raise CANONRIGError("journal is append-only; refusing existing path")
    with jp.open("x",encoding="utf-8",newline="\n") as f:
        for event in events:f.write(canonical_json(event))
    return {"schema_version":"canonrig.workflow-run/v1","workflow_id":w["id"],"run_id":run_id,"state":state,"events":len(events),"adapter_id":adapter_obj.adapter_id,"adapter_version":adapter_obj.adapter_version,"terminal_digest":events[-1]["digest"],"results":results,"side_effect":"none" if dry_run else "fixture-only"}

EVENT_FIELDS={"schema_version","seq","correlation_id","run_id","workflow_digest","contract_digest","adapter_id","adapter_version","step_id","tool","tool_version","input_digest","request_digest","response_digest","idempotency_key_digest","kind","state","result","error_code","error_detail","prev_digest","digest"}
def replay(path):
    try:rows=[strict_json_loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines()]
    except Exception as e:raise CANONRIGError(f"invalid journal: {e}") from e
    if len(rows)<5 or any(not isinstance(r,dict) or set(r)!=EVENT_FIELDS for r in rows):raise CANONRIGError("invalid journal events")
    if [r["state"] for r in rows[:3]]!=["DRAFT","VALIDATED","READY"] or rows[-1]["state"] not in TERMINAL:raise CANONRIGError("invalid journal trajectory")
    identity=(rows[0]["correlation_id"],rows[0]["run_id"],rows[0]["workflow_digest"])
    allowed={"DRAFT":{"VALIDATED"},"VALIDATED":{"READY"},"READY":{"RUNNING","BLOCKED"},"RUNNING":{"RUNNING","FAILED","SUCCEEDED"},"FAILED":{"FAILED"},"BLOCKED":{"BLOCKED"},"SUCCEEDED":set()}
    for i,r in enumerate(rows):
        if r["seq"]!=i+1 or (r["correlation_id"],r["run_id"],r["workflow_digest"])!=identity:raise CANONRIGError("journal identity mismatch")
        if r["prev_digest"]!=(rows[i-1]["digest"] if i else None):raise CANONRIGError("journal chain mismatch")
        unsigned=dict(r);claimed=unsigned.pop("digest")
        if claimed!=value_digest(unsigned):raise CANONRIGError("journal event digest mismatch")
        if i and r["state"] not in allowed[rows[i-1]["state"]]:raise CANONRIGError("illegal state transition")
        provenance=("contract_digest","adapter_id","adapter_version","step_id","tool","tool_version","input_digest","request_digest","response_digest","idempotency_key_digest")
        if r["kind"]=="state" and (any(r[x] is not None for x in provenance) or any(r[x] is not None for x in ("result","error_code","error_detail"))):raise CANONRIGError("invalid state event semantics")
        if r["kind"]=="step":
            if any(not isinstance(r[x],str) or not r[x] for x in ("contract_digest","adapter_id","adapter_version","step_id","tool","tool_version","input_digest","request_digest")):raise CANONRIGError("missing step provenance")
            if r["error_code"] is None and r["state"]!="RUNNING" or r["error_code"] is not None and r["state"]!="FAILED":raise CANONRIGError("invalid adapter result semantics")
            if (value_digest(r["result"]) if r["result"] is not None else None)!=r["response_digest"]:raise CANONRIGError("journal response digest mismatch")
        elif r["kind"]!="state":raise CANONRIGError("invalid event kind")
        if _contains_secret(r.get("result")) or _contains_secret(r.get("error_detail")):raise CANONRIGError("credential-shaped value in journal")
    return {"schema_version":"canonrig.replay/v1","workflow_id":identity[0],"run_id":identity[1],"events":len(rows),"final_state":rows[-1]["state"],"terminal_digest":rows[-1]["digest"],"digest":value_digest(rows)}

MUTATION_IDS=("missing-input","bad-output","denied-scope","timeout","duplicate-non-idempotent-retry","unknown-state","illegal-transition","postcondition-mismatch")
def mutate(w,contracts_root=None,adapter="fixture"):
    validate_workflow(w,contracts_root); contracts=[x[1] for x in _contexts(w,contracts_root)]; ad=FixtureAdapter() if adapter=="fixture" else ShadowAdapter()
    with tempfile.TemporaryDirectory() as td:baseline=run_workflow(w,Path(td)/"b.jsonl",contracts_root=contracts_root,adapter=adapter)
    results=[]
    with tempfile.TemporaryDirectory() as td:
        for name in MUTATION_IDS:
            observed_run=run_workflow(w,Path(td)/(name+".jsonl"),contracts_root=contracts_root,adapter=adapter,faults={name})
            observed=observed_run["state"]
            killed=observed != "SUCCEEDED"
            row={"mutation":name,"killed":killed,"status":"FAIL" if killed else "PASS","observed":observed,"terminal_digest":observed_run["terminal_digest"]}
            row["evidence_digest"]=value_digest(row);results.append(row)
    killed=sum(x["killed"] is True for x in results); total=len(results)
    summary={"schema_version":"canonrig.mutations/v1","workflow_digest":value_digest(w),"contract_digests":contracts,"adapter_id":ad.adapter_id,"adapter_version":ad.adapter_version,"baseline_state":baseline["state"],"baseline_terminal_digest":baseline["terminal_digest"],"expected_mutations":list(MUTATION_IDS),"results":results,"killed":killed,"total":total,"kill_rate":killed/total if total else 0}
    summary["summary_digest"]=value_digest(summary)
    return summary

def promote(r,w=None,journal=None,contracts_root=None):
    required={"schema_version","workflow_digest","contract_digests","adapter_id","adapter_version","baseline_state","baseline_terminal_digest","expected_mutations","results","killed","total","kill_rate","summary_digest"}
    if not isinstance(r,dict) or set(r)!=required or r.get("schema_version")!="canonrig.mutations/v1":raise CANONRIGError("invalid mutation summary")
    unsigned=dict(r);claimed=unsigned.pop("summary_digest")
    if claimed!=value_digest(unsigned):raise CANONRIGError("mutation summary digest mismatch")
    if w is None or journal is None:raise CANONRIGError("promotion requires workflow case and baseline journal")
    validate_workflow(w,contracts_root)
    actual_contracts=[x[1] for x in _contexts(w,contracts_root)]
    actual_replay=replay(journal)
    journal_rows=[strict_json_loads(x) for x in Path(journal).read_text(encoding="utf-8").splitlines()]
    journal_adapters={(x["adapter_id"],x["adapter_version"]) for x in journal_rows if x["kind"]=="step"}
    expected_adapter=(r["adapter_id"],r["adapter_version"])
    if r["workflow_digest"]!=value_digest(w) or r["contract_digests"]!=actual_contracts or journal_adapters!={expected_adapter} or r["baseline_terminal_digest"]!=actual_replay["terminal_digest"] or r["baseline_state"]!=actual_replay["final_state"]:raise CANONRIGError("promotion provenance mismatch")
    valid_digest=lambda x:isinstance(x,str) and bool(re.fullmatch(r"[0-9a-f]{64}",x))
    if not valid_digest(r["workflow_digest"]) or not valid_digest(r["baseline_terminal_digest"]) or not isinstance(r["contract_digests"],list) or not r["contract_digests"] or not all(valid_digest(x) for x in r["contract_digests"]) or not all(isinstance(r[x],str) and r[x] for x in ("adapter_id","adapter_version")):raise CANONRIGError("invalid mutation provenance")
    rows=r["results"] if isinstance(r["results"],list) else []
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"mutation","killed","status","observed","terminal_digest","evidence_digest"} or not valid_digest(row["terminal_digest"]):raise CANONRIGError("invalid mutation evidence")
        unsigned=dict(row);claim=unsigned.pop("evidence_digest")
        if claim!=value_digest(unsigned):raise CANONRIGError("mutation evidence digest mismatch")
    by={x["mutation"]:x["killed"] for x in rows};critical={"denied-scope","duplicate-non-idempotent-retry","unknown-state","illegal-transition"};killed=sum(x is True for x in by.values());total=len(rows);rate=killed/total if total else 0
    complete=set(by)==set(MUTATION_IDS) and r["expected_mutations"]==list(MUTATION_IDS);consistent=r["killed"]==killed and r["total"]==total and r["kill_rate"]==rate;nonreg=r["baseline_state"]=="SUCCEEDED";ok=complete and consistent and nonreg and all(by.get(x) for x in critical) and rate>=.9
    return {"schema_version":"canonrig.workflow-promotion/v1","decision":"ACCEPT" if ok else "REJECT","critical_kill_rate":sum(bool(by.get(x)) for x in critical)/len(critical),"kill_rate":rate,"non_regression":nonreg,"complete":complete,"consistent":consistent,"side_effect":"none"}
