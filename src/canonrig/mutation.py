import json
import shutil
from pathlib import Path
from .errors import CANONRIGError
from .manifest import load_manifest
from .snapshot import load_snapshot
from .util import canonical_json, dump_json

MUTATIONS=("delete-project-plan","break-relative-link","inject-absolute-path","inject-local-binding","not-run-to-pass","delete-task-owner","delete-task-ac","delete-route","delete-memory")

def _write_case(root, original, files, mutation):
    case=root/mutation; snap=case/"snapshot"; snap.mkdir(parents=True)
    for name,text in files.items():
        p=snap/name; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(text,encoding="utf-8",newline="\n")
    m={k:v for k,v in original.items() if not k.startswith("_")}
    m["id"]=f"{original['id']}-{mutation}"[:64]; m["source"]={"type":"directory","path":"snapshot","sha256":""}
    dump_json(case/"manifest.json",m)
    return case/"manifest.json"

def generate_mutations(manifest_path, output):
    m=load_manifest(manifest_path); base=load_snapshot(m); out=Path(output)
    if out.exists(): raise CANONRIGError("mutation output already exists")
    out.mkdir(parents=True)
    made=[]
    for mutation in MUTATIONS:
        f=dict(base)
        if mutation=="delete-project-plan": f.pop(next(p for p in m["required_files"] if "PROJECT-PLAN" in p),None)
        elif mutation=="break-relative-link":
            p=next(p for p in f if p.endswith(".md")); f[p]+="\n[broken](missing/never.md)\n"
        elif mutation=="inject-absolute-path":
            p=next(iter(f)); f[p]+="\nHost path: C:/Users/Rick/private/work\n"
        elif mutation=="inject-local-binding": f["LOCAL-BINDINGS.local.md"]="# synthetic marker only\n"
        elif mutation=="not-run-to-pass":
            x=next(x for x in m["status_expectations"] if x["expected"]=="NOT-RUN"); f[x["path"]]=f[x["path"]].replace("NOT-RUN","PASS")
        elif mutation=="delete-task-owner":
            x=m["tasks"][0]; f[x["path"]]=f[x["path"]].replace(x["owner_marker"],"OWNER_REMOVED")
        elif mutation=="delete-task-ac":
            x=m["tasks"][0]; f[x["path"]]=f[x["path"]].replace(x["ac_marker"],"AC_REMOVED")
        elif mutation=="delete-route":
            x=m["routes"][0]; f[x["path"]]=f[x["path"]].replace(x["marker"],"ROUTE_REMOVED")
        elif mutation=="delete-memory":
            for p in list(f):
                if "memory" in p.casefold() and p.endswith(".md"): del f[p]
        made.append(str(_write_case(out,m,f,mutation)))
    return made
