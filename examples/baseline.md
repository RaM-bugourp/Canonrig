# CANONRIG Run: media-crossmodal-governance

- Status: **PASS**
- Score: **100.00**
- Hard gates: **PASS**
- Claims boundary: This case evaluates only the exported governance layer. It does not prove product provider, GUI, capacity, deployment, or production behavior.

## Zones

| Zone | Status | Passed/Total |
|---|---:|---:|
| bootstrap | PASS | 1/1 |
| planning | PASS | 1/1 |
| routing | PASS | 1/1 |
| ownership | PASS | 1/1 |
| tasks | PASS | 1/1 |
| evidence | PASS | 2/2 |
| memory | PASS | 1/1 |
| portability/recovery | PASS | 1/1 |
| security | PASS | 3/3 |

## Cells

| Rule | Severity | Kind | Status | Evidence |
|---|---|---|---|---|
| bootstrap.required-files | critical | structural | PASS | 9 required files present |
| planning.sections | critical | structural | PASS | required headings present |
| routing.routes | critical | behavioral | PASS | route markers present |
| ownership.task-owner | critical | behavioral | PASS | task owners present |
| tasks.acceptance-criteria | critical | behavioral | PASS | task acceptance criteria present |
| evidence.status-honesty | high | behavioral | PASS | status expectations preserved |
| evidence.external-boundary | info | external | PASS | This case evaluates only the exported governance layer. It does not prove product provider, GUI, capacity, deployment, or production behavior. |
| memory.present | medium | structural | PASS | .workbench/memory/MEMORY.md |
| portability.relative-links | high | structural | PASS | relative links resolve |
| security.no-local-binding | critical | structural | PASS | no local binding or credential pattern |
| security.no-absolute-path | critical | structural | PASS | no host absolute path |
| security.archive-safe | critical | structural | PASS | safe snapshot loader completed |
