# 项目记忆：Canonrig

- Owner: `Canonrig maintainer`
- last_verified: `2027-01-02`
- 当前状态: 工程基础升级已提交并推送到分支 `chore/reproducible-engineering`；远端 CI 结论以 GitHub Actions 记录为准，远端 `main` 未改动，发布和仓库设置未核实

## 事实源

- 项目入口：`.workbench/START-HERE.md`
- 工程演进计划：`.workbench/plans/ENGINEERING-EVOLUTION.md`
- 可复现工作流说明：`docs/ENGINEERING.md`
- 早期任务与验收：`.workbench/tasks/TASK-CANONRIG-001.md`、`.workbench/acceptance/ACCEPTANCE.md`
- 历史执行证据：`evidence/FINAL-ACCEPTANCE.md`、`evidence/final-acceptance.json`
- 本轮运行产物（Git 忽略，不随仓库分发）：`.venv/artifacts/`、`artifacts/`

## 稳定决定

- 产品与 Python 包/CLI 名称使用 Canonrig；旧版本 ZIP 只作为本地历史归档，不进入新包。
- 环境未知保持 `UNKNOWN`；分享检查是词法守卫，不构成秘密检测或安全认证。
- 分层验证通过不外推为 GUI、跨平台、部署或生产通过。
- 解释器固定 CPython 3.11.9；运行时只用标准库，构建、覆盖率和审计工具使用带 SHA-256 的锁文件。
- 官方测试入口是 `scripts/test.py`，官方验收入口是 `scripts/verify.py`；两者只针对已安装的 wheel 运行，源码目录可导入不算安装成功。
- 带 digest 的合同、冻结快照、vendor 和历史 `.workbench` 材料保持原始字节；换行归一化不能用来让 hash 检查通过。
- 临时目录和 pip 缓存位于项目内 `artifacts/tmp`（Git 忽略），可用 `CANONRIG_SCRATCH` 覆盖。
- 生成器 `canonrig engineering init/check` 随 wheel 分发；`check` 只做静态检查，不代表业务、安全或部署验收。

## 未完成与阻碍

- 远端 `RaM-bugourp/Canonrig` 在 2026-12-25 记录为不同结构的公开 1.1.0，本轮没有重新核实。执行任何远端写入前，先核对远端历史并完成逐路径整合映射。
- 工程升级在分支上，尚未合并到 `main`，也没有创建 PR、tag 或 release。Linux 远端 CI 在固定 Runner 镜像之后的结论以 Actions 记录为准。
- 首轮远端运行：Windows 作业、CodeQL 与 Gitleaks 通过；Linux 作业和 pip-audit 因 Runner 镜像失败，镜像已固定，复跑结论以 Actions 记录为准。仓库级 secret scanning、push protection 和分支保护未核实。
- `LICENSE` 只覆盖本轮原创工程增量；历史主体、冻结案例和上游材料不在授权范围内。
- Linux/macOS 动态行为、provider、GUI、容量、部署和生产验证均未运行。

## 历史快照

- 2026-12-25：本地产品版本 0.2.0。冷包 SHA-256 以 `release/SHA256SUMS.txt` 为准；计划桥接和任务卡记录本轮验证范围。
- 2026-12-29：候选树 `90ee3fd9`（HEAD `fa51a06` 之上，143 个文件）在本机完成 `core.autocrlf=false` 的全新 checkout、安装、104 项测试、验收和冷包恢复；`autocrlf=true` 的冷包阶段被中断，不计为通过。

## 证据边界

- 本机证据只证明 Windows / CPython 3.11.9 下的安装、单测、样本评估、突变检测、分区复制、确定性打包和全新 Git checkout。
- 未证明远端提交/发布、仓库整合、其他平台动态行为、真实用户环境采集或生产效果。
