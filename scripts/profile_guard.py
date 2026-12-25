#!/usr/bin/env python3
"""Small, dependency-free lexical guard for shareable environment profiles."""
import re


# These are deliberately lexical rules.  They are not a credential detector and
# do not claim to identify every secret; they catch the high-confidence forms
# that must never enter a shareable profile.
PATH_RULES = (
    re.compile(r"(?i)\b[A-Z]:[\\/][^\s`'\")>]+"),
    re.compile(r"(?i)(?:\\\\[^\s`'\")>]+|/Users/[^\s`'\")>]+|/home/[^\s`'\")>]+)"),
    re.compile(r"(?i)file://[^\s`'\")>]+"),
)
SECRET_RULES = (
    re.compile(r"(?i)BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY"),
    re.compile(r"(?i)\b(?:api[_-]?key|access[_-]?token|auth[_-]?token|secret|password|token)\s*[:=]\s*[\"']?[A-Za-z0-9_./+=:-]{12,}"),
)
TABLE_ROW = re.compile(r"^\|\s*[^|]+\|\s*([^|]+?)\s*\|\s*[^|]+\s*\|\s*$")


def violations(text: str) -> list[str]:
    """Return rule names for text that cannot pass the share review."""
    found = []
    if any(rule.search(text) for rule in PATH_RULES):
        found.append("host-path")
    if any(rule.search(text) for rule in SECRET_RULES):
        found.append("secret-shaped")
    # Every data cell in the environment table is intentionally UNKNOWN until
    # an explicitly sourced value is reviewed.  This prevents guessed values
    # from silently replacing the placeholder.
    for line in text.splitlines():
        match = TABLE_ROW.match(line)
        if match and not re.fullmatch(r"[-: ]+", match.group(1).strip()) and not line.lstrip().startswith("| 字段 |") and match.group(1).strip() != "UNKNOWN":
            found.append("unknown-overridden")
            break
    return found


def validate(text: str) -> bool:
    return not violations(text)


if __name__ == "__main__":
    import sys
    print("PASS" if validate(sys.stdin.read()) else "REJECT")
