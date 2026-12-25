# 评分

PASS 得规则权重，其他状态得 0；score 为已得权重/总权重 ×100。severity `critical` 或 policy 指定规则为 hard gate。任何 hard gate 非 PASS 时整体 FAIL，即使 score 很高。UNKNOWN、NOT-RUN、BLOCKED 均不会自动绿；外部边界可如实 NOT-RUN，但若 manifest 把它声明为 required hard gate 则失败。
