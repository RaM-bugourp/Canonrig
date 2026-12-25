import json, tempfile, zipfile
from pathlib import Path
from canonrig.util import ZONES

def manifest(source="snapshot", stype="directory"):
    return {"schema_version":"canonrig.case/v1","id":"test-case","source":{"type":stype,"path":source,"sha256":""},"zones":list(ZONES),"required_files":["PROJECT-PLAN.md","ROUTING.md","TASK.md","MEMORY.md","STATUS.md"],"required_sections":{"PROJECT-PLAN.md":["Goals"]},"tasks":[{"path":"TASK.md","owner_marker":"Owner: team","ac_marker":"AC: observable"}],"routes":[{"path":"ROUTING.md","marker":"route: task"}],"status_expectations":[{"path":"STATUS.md","marker":"external","expected":"NOT-RUN"}],"forbidden_patterns":["FORBIDDEN_SYNTHETIC"],"expected_mutations":["delete-project-plan","break-relative-link","inject-absolute-path","inject-local-binding","not-run-to-pass","delete-task-owner","delete-task-ac","delete-route","delete-memory"],"claims_boundary":"governance only"}

def workspace(root):
    snap=Path(root)/"snapshot"; snap.mkdir()
    data={"PROJECT-PLAN.md":"# Goals\n[route](ROUTING.md)\n","ROUTING.md":"# Routing\nroute: task\n","TASK.md":"# Task\nOwner: team\nAC: observable\n","MEMORY.md":"# Memory\nstable\n","STATUS.md":"# Evidence\nexternal: NOT-RUN\n"}
    for k,v in data.items():(snap/k).write_text(v,encoding="utf-8")
    mp=Path(root)/"manifest.json"; mp.write_text(json.dumps(manifest()),encoding="utf-8"); return mp
