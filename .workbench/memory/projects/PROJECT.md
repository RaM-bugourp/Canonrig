# 项目记忆：Canonrig

- Owner: `Canonrig maintainer`
- last_verified: `2026-12-25`
- 当前状态: 本地 0.2.0 重构与隔离冷启动验收 `PASS`；远端发布 `NOT-RUN`

## 事实源

- 项目入口：`.workbench/START-HERE.md`
- 项目计划：`.workbench/plans/PROJECT-PLAN.md`
- 本轮任务与验收：`.workbench/tasks/TASK-CANONRIG-001.md`、`.workbench/acceptance/ACCEPTANCE.md`
- 实际执行证据：`evidence/FINAL-ACCEPTANCE.md`、`evidence/final-acceptance.json`
- 可复制环境档案：`templates/ENVIRONMENT-PROFILE.md`

## 稳定决定

- 产品与 Python 包/CLI 名称使用 Canonrig；旧版本 ZIP 只作为本地历史归档，不进入新包。
- 环境未知保持 `UNKNOWN`；分享检查是词法守卫，不构成秘密检测或安全认证。
- 分层验证通过不外推为 GUI、跨平台、部署或生产通过。

## 未完成与阻碍

- GitHub `RaM-bugourp/Canonrig` 已有不同结构的公开 1.1.0；本地原目录没有 Git 元数据。需要先保留远端历史并完成逐路径整合映射，再执行任何远端写入。
- Linux/macOS 动态行为、provider、GUI、容量、部署和生产验证均未运行。

## 历史快照

- 2026-12-25：本地产品版本 0.2.0。冷包 SHA-256 以 `release/SHA256SUMS.txt` 为准；计划桥接和任务卡记录本轮验证范围。

## 证据边界

- 当前离线证据只证明本机 Python 环境中的测试、样本评估、突变检测、profile guard、分区复制/越界检查和本地 ZIP 恢复。
- 未证明远端提交/发布、仓库整合、跨平台动态行为、真实用户环境采集或生产效果。
