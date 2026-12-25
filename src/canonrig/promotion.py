import json
from pathlib import Path
from .errors import CANONRIGError

def _read(path):
    try: return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception as e: raise CANONRIGError(f"invalid JSON: {path}: {e}") from e

def decide(baseline_path,candidate_path,policy_path):
    b,c,p=map(_read,(baseline_path,candidate_path,policy_path))
    reasons=[]
    if c.get("status")!="PASS" or not c.get("hard_gates",{}).get("passed"): reasons.append("candidate hard gates or status failed")
    if c.get("score",0)<p["minimum_score"]: reasons.append("candidate below minimum score")
    if p.get("non_regression") and c.get("score",0)<b.get("score",0): reasons.append("score regression")
    bc={x["rule_id"]:x["status"] for x in b.get("cells",[])}; cc={x["rule_id"]:x["status"] for x in c.get("cells",[])}
    reg=sorted(r for r,s in bc.items() if s=="PASS" and cc.get(r)!="PASS")
    if reg: reasons.append("rule regression: "+", ".join(reg))
    kr=c.get("mutation_summary",{}).get("kill_rate")
    if kr is None or kr<p["minimum_mutation_kill_rate"]: reasons.append("mutation kill rate gate failed or missing")
    return {"schema_version":"canonrig.promotion/v1","decision":"ACCEPT" if not reasons else "REJECT","reasons":reasons,"baseline_case":b.get("case_id"),"candidate_case":c.get("case_id"),"baseline_score":b.get("score"),"candidate_score":c.get("score"),"mutation_kill_rate":kr,"side_effect":"none; decision only"}
