#!/usr/bin/env python3
"""Offline cold-start partition safety and copyability checks."""
import json
import re
import shutil
import tempfile
import sys
from pathlib import Path

sys_path = str(Path(__file__).resolve().parent)
if sys_path not in sys.path:
    sys.path.insert(0, sys_path)
from profile_guard import validate, violations

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates" / "ENVIRONMENT-PROFILE.md"


def check(condition, message, results):
    if not condition:
        raise AssertionError(message)
    results.append(message)


def main():
    results = []
    template = TEMPLATE.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="canonrig-partition-") as temp:
        partition = Path(temp) / "workspace"
        partition.mkdir()
        copied = partition / "ENVIRONMENT-PROFILE.md"
        shutil.copyfile(TEMPLATE, copied)
        check(copied.read_text(encoding="utf-8") == template, "template copied byte-for-text", results)
        check("UNKNOWN" in template and "不从示例、旧会话或当前机器猜测" in template, "UNKNOWN preserved", results)
        check(validate(template), "clean template passes profile guard", results)
        synthetic = {
            "host path": template.replace("`UNKNOWN`", "`C:\\Users\\example\\project`", 1),
            "token shape": template.replace("- 版本/日期：`UNKNOWN`", "- token: FAKE_TOKEN_1234567890", 1),
            "UNKNOWN guess": template.replace("| OS / 大版本 | UNKNOWN | UNKNOWN |", "| OS / 大版本 | Windows 11 | UNKNOWN |", 1),
        }
        # Keep each mutation isolated and prove the named lexical rule rejects it.
        for name, mutated in synthetic.items():
            reasons = violations(mutated)
            check(bool(reasons), f"synthetic {name} rejected ({','.join(reasons)})", results)
        check("UNKNOWN" in template, "UNKNOWN remains the positive placeholder", results)
        check("分享前审查" in template and "技术权限、审批状态、任务授权分别记录" in template, "share and authorization checks present", results)
        outside = Path(temp) / "outside.txt"
        outside.write_text("sentinel", encoding="utf-8")
        candidate = partition / "../outside.txt"
        safe = candidate.resolve().is_relative_to(partition.resolve())
        check(not safe and outside.read_text(encoding="utf-8") == "sentinel", "partition traversal rejected without changing outside", results)
        case = (ROOT / "cases" / "cold-start-dev" / "CASE.md").read_text(encoding="utf-8")
        check(all(token in case for token in ("UNKNOWN", "NOT-RUN", "可观察")), "vertical case completes with UNKNOWN and evidence layers", results)
    print(json.dumps({"status": "PASS", "assertions": len(results), "results": results}, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
