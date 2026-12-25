def markdown(run):
    lines=[f"# CANONRIG Run: {run['case_id']}","",f"- Status: **{run['status']}**",f"- Score: **{run['score']:.2f}**",f"- Hard gates: **{'PASS' if run['hard_gates']['passed'] else 'FAIL'}**",f"- Claims boundary: {run['claims_boundary']}","","## Zones","","| Zone | Status | Passed/Total |","|---|---:|---:|"]
    for z,v in run["zones"].items(): lines.append(f"| {z} | {v['status']} | {v['passed']}/{v['total']} |")
    lines += ["","## Cells","","| Rule | Severity | Kind | Status | Evidence |","|---|---|---|---|---|"]
    for c in run["cells"]: lines.append(f"| {c['rule_id']} | {c['severity']} | {c['kind']} | {c['status']} | {'; '.join(c['evidence'])} |")
    return "\n".join(lines)+"\n"
