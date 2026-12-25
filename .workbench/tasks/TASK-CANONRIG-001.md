# TASK-CANONRIG-001 · Canonrig 重构与冷启动验证

- Owner: `canonrig-implement`
- 状态: `PASS`（lead独立复核通过；远端迁移/发布待独立处理）
- 范围: 项目内离线改名、环境表单、冷启动隔离验证脚本、小型纵向 case、打包与验收证据。
- 保护项: 不做 Git 写操作/网络/push；不收真实路径、秘密、账号、个人目录；不全仓扫描宿主环境；不删除失败证据；不把离线 PASS 扩大为生产或跨平台证明。
- 冲突决策: 本轮用户明确要求直接执行且 never ask。复制模板时不得要求逐次审批；仍记录隐私最小化、UNKNOWN 不猜、来源标注、权限/授权边界和外部动作可撤销透明性。

## 可观察 AC

- AC-1: 所有用户可见产品名、Python 包/CLI/schema 主标识统一为 Canonrig；`rg` 旧名命中逐项归类，遗留仅迁移历史/第三方/必要兼容/历史证据并解释。
- AC-2: 可复制档案表单含 OS/arch/shell/editor/lang/runtime/package/lockfile/container/tool commands/source refs/permissions/authorization/AC/evidence layers/share review；未填事实为 UNKNOWN；明确不索取真实路径、秘密、个人目录或全仓扫描结果。
- AC-3: 冷启动 selftest 在临时副本中验证路径穿越/绝对路径拒绝、UNKNOWN 保留、秘密与本机绑定拦截、复制模板后最小 case 可完成；断言全部通过并输出机器可读结果。
- AC-4: 小型纵向 case 覆盖表单复制→事实源/规划→任务卡→分层证据/交接，能由脚本验证。
- AC-5: `python scripts/verify.py` exit 0，覆盖项目测试、规则评估、分区 selftest 与安全扫描。
- AC-6: 确定性 ZIP 在全新临时目录解压恢复后再次执行 verify exit 0；ZIP 成员与白名单一致。
- AC-7: 命令、exit code、覆盖范围和 NOT-RUN 边界写入交接；不执行 Git 写操作、网络或 push。

## 阶段

1. 规划：PASS，桥接、项目计划、任务卡和阶段 AC 已落盘。
2. 实现：PASS，改名、模板、脚本、纵向 case、文档与 release 已完成。
3. Worker 验收：PASS，主验证/partition/新临时目录解压恢复均 exit 0；旧名搜索无命中。
4. 独立验收：PASS；lead 复跑主验收和新目录冷恢复均 exit 0。

## 已观察到的失败与修正

- 首轮 verify 子进程未继承 `src` 搜索路径：exit 1；修复为显式 `PYTHONPATH` 后通过，失败输出保留在执行记录。
- 一次恢复检查误调用源目录脚本：虽然 exit 0，但不算隔离恢复证据；随后改为实际调用解压目录脚本，verify/partition 均 exit 0。
- lead补充验收发现旧 selftest 未对合成档案执行分享前检查，且报告测试数硬编码；新增 `scripts/profile_guard.py` 并在隔离副本测主机路径、假 token 形状、UNKNOWN 猜测覆盖三类拒绝；正例UNKNOWN通过。verify 使用 unittest `TestResult.testsRun` 与 skipped 汇总。
- lead 独立复跑 `python scripts/verify.py` exit 0：48 tests，1 skipped，0 failures/errors；9 zones PASS/100分、mutation 9/9、promotion ACCEPT、selftest 10 assertions PASS。`python scripts/package.py` exit 0。最终 ZIP SHA-256 以 ZIP 外置 `release/SHA256SUMS.txt` 为准；重打包 hash 稳定。新临时目录解压后的包内 verify 和 partition_selftest 均 exit 0。verify 中保留一条预期负例的 `manifest unreadable` stderr，主命令仍 exit 0，负例被正确拒绝。
- release 旧名 `zone-harness-grid-0.1.0.zip` 保留作历史归档；`package.py` payload 仅遍历显式 INCLUDE 项且 EXCLUDE release，历史包不进入新包。
- 本机 `rg` 不在 PATH，PowerShell 只读搜索替代；旧名无命中。
