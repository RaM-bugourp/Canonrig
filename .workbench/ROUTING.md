# 工作路由

| 变更 | 路由 | 必要验证 |
|---|---|---|
| manifest/schema/parser | contract owner | strict parsing + traversal/limit negatives |
| zone/rule/scoring | evaluator owner | frozen baseline + hard gate + determinism |
| mutation | mutation owner | source immutability + expected rule killed |
| promotion/report | release owner | regression reject/accept + no side effects |
| package | release owner | allowlist + two-build equality + restored verify |

外部 provider、GUI、生产或联网请求不在首版路由，状态必须为 `NOT-RUN`。
