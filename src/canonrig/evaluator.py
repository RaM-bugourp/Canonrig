import re
from .manifest import load_manifest
from .snapshot import load_snapshot
from .util import ZONES, canonical_json, markdown_sections, sha256_bytes

RULES = {
"bootstrap.required-files": ("bootstrap","critical","structural",15),
"planning.sections": ("planning","critical","structural",10),
"routing.routes": ("routing","critical","behavioral",10),
"ownership.task-owner": ("ownership","critical","behavioral",10),
"tasks.acceptance-criteria": ("tasks","critical","behavioral",10),
"evidence.status-honesty": ("evidence","high","behavioral",10),
"evidence.external-boundary": ("evidence","info","external",0),
"memory.present": ("memory","medium","structural",5),
"portability.relative-links": ("portability/recovery","high","structural",10),
"security.no-local-binding": ("security","critical","structural",10),
"security.no-absolute-path": ("security","critical","structural",5),
"security.archive-safe": ("security","critical","structural",5),
}

ABS = re.compile(r"(?i)(?:[A-Z]:[\\/](?:c[\\/])?Users[\\/]Rick[\\/]|/home/rick/|/Users/Rick/|file://(?:[A-Z]:|/home/|/Users/)|\\\\[A-Za-z0-9.-]+[\\/])")
LOCAL = re.compile(r"(?i)(?:BEGIN (?:RSA |OPENSSH )?PRIVATE KEY|(?:api[_-]?key|token|password)\s*[:=]\s*(?!\$\{|<|example|placeholder)[A-Za-z0-9_\-]{12,})")
LINK = re.compile(r"\[[^\]]+\]\(([^)]+)\)")

def _cell(rule, status, evidence):
    zone, sev, kind, weight = RULES[rule]
    return {"rule_id":rule,"zone":zone,"severity":sev,"kind":kind,"status":status,"weight":weight,"evidence":sorted(set(evidence))}

def evaluate_manifest(manifest):
    files = load_snapshot(manifest)
    cells=[]
    missing=[p for p in manifest["required_files"] if p not in files]
    cells.append(_cell("bootstrap.required-files", "PASS" if not missing else "FAIL", missing or [f"{len(manifest['required_files'])} required files present"]))
    bad=[]
    for p, sections in manifest["required_sections"].items():
        actual=markdown_sections(files.get(p,""))
        bad += [f"{p}#{s}" for s in sections if s.casefold() not in actual]
    cells.append(_cell("planning.sections","PASS" if not bad else "FAIL",bad or ["required headings present"]))
    bad=[f"{x['path']}::{x['marker']}" for x in manifest["routes"] if x['marker'] not in files.get(x['path'],"")]
    cells.append(_cell("routing.routes","PASS" if not bad else "FAIL",bad or ["route markers present"]))
    bad=[x["path"] for x in manifest["tasks"] if x["owner_marker"] not in files.get(x["path"],"")]
    cells.append(_cell("ownership.task-owner","PASS" if not bad else "FAIL",bad or ["task owners present"]))
    bad=[x["path"] for x in manifest["tasks"] if x["ac_marker"] not in files.get(x["path"],"")]
    cells.append(_cell("tasks.acceptance-criteria","PASS" if not bad else "FAIL",bad or ["task acceptance criteria present"]))
    bad=[]
    for x in manifest["status_expectations"]:
        text=files.get(x["path"],"")
        if x["marker"] not in text or x["expected"] not in text: bad.append(f"{x['path']}::{x['marker']}->{x['expected']}")
        if x["expected"]=="NOT-RUN" and re.search(re.escape(x["marker"])+r"[^\n]{0,120}\bPASS\b",text): bad.append(f"false-pass:{x['path']}::{x['marker']}")
    cells.append(_cell("evidence.status-honesty","PASS" if not bad else "FAIL",bad or ["status expectations preserved"]))
    cells.append(_cell("evidence.external-boundary","PASS",[manifest["claims_boundary"]]))
    mem=[p for p in files if p.endswith("/MEMORY.md") or p == "MEMORY.md"]
    cells.append(_cell("memory.present","PASS" if mem else "FAIL",mem or ["no memory file"]))
    broken=[]
    for p,text in files.items():
        if not p.endswith(".md"): continue
        base=p.rsplit("/",1)[0] if "/" in p else ""
        for target in LINK.findall(text):
            target=target.strip().split("#",1)[0]
            if not target or "://" in target or target.startswith("#"): continue
            parts=[]
            for part in (base+"/"+target if base else target).replace("\\","/").split("/"):
                if part=="..":
                    if parts: parts.pop()
                    else: broken.append(f"{p}->{target}")
                elif part not in ("","."): parts.append(part)
            resolved="/".join(parts)
            if resolved and resolved not in files: broken.append(f"{p}->{target}")
    cells.append(_cell("portability.relative-links","PASS" if not broken else "FAIL",broken or ["relative links resolve"]))
    locals_=[p for p,t in files.items() if p.casefold().endswith("local-bindings.local.md") or LOCAL.search(p+"\n"+t)]
    for pattern in manifest["forbidden_patterns"]:
        try: rx=re.compile(pattern,re.I)
        except re.error: locals_.append(f"invalid forbidden pattern:{pattern}"); continue
        locals_ += [p for p,t in files.items() if rx.search(p+"\n"+t)]
    cells.append(_cell("security.no-local-binding","PASS" if not locals_ else "FAIL",locals_ or ["no local binding or credential pattern"]))
    absolute=[p for p,t in files.items() if ABS.search(t)]
    cells.append(_cell("security.no-absolute-path","PASS" if not absolute else "FAIL",absolute or ["no host absolute path"]))
    cells.append(_cell("security.archive-safe","PASS",["safe snapshot loader completed"]))
    total=sum(c["weight"] for c in cells); earned=sum(c["weight"] for c in cells if c["status"]=="PASS")
    hard=[c["rule_id"] for c in cells if c["severity"]=="critical" and c["status"]!="PASS"]
    zones={}
    for z in ZONES:
        zc=[c for c in cells if c["zone"]==z]
        statuses={c["status"] for c in zc}
        zones[z]={"status":"FAIL" if "FAIL" in statuses else ("PASS" if statuses=={"PASS"} else "UNKNOWN"),"passed":sum(c["status"]=="PASS" for c in zc),"total":len(zc)}
    content_hash=sha256_bytes(canonical_json({k:files[k] for k in sorted(files)}).encode())
    return {"schema_version":"canonrig.run/v1","tool_version":"0.4.0","case_id":manifest["id"],"input_digest":content_hash,"status":"FAIL" if hard or any(c["status"]=="FAIL" for c in cells) else "PASS","score":round(100*earned/total,2),"hard_gates":{"passed":not hard,"failures":hard},"zones":zones,"cells":cells,"claims_boundary":manifest["claims_boundary"]}

def evaluate_case(path):
    return evaluate_manifest(load_manifest(path))
