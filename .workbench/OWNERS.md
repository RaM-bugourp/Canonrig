# Owners

- Maintainer：范围、政策冻结、最终决策。
- Contract owner：schema、manifest、ZIP 安全读取。
- Evaluator owner：规则目录、zone、状态、分数与硬门禁。
- Mutation owner：隔离副本、突变归因、kill 统计。
- Verification owner：测试、复跑、证据，不与实现声明混同。
- Release owner：显式 allowlist、哈希、恢复演练；无权自动覆盖框架或样本。

首版角色可由同一执行者承担，但证据中必须区分实现运行与最终独立验收。
