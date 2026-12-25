# 验收记录

## 2026-12-25 · Canonrig 重构 worker 验收

- `python scripts/verify.py`：exit 0，Python 3.12.14；48 tests，47 pass/1 skip（平台 symlink 不可用）；9 个 zone 全 PASS、score 100、mutations 9/9、promotion ACCEPT。
- 内含 partition selftest：10/10 assertions PASS，覆盖模板复制、UNKNOWN、分享前词法守卫正反例、授权与分享审查、穿越拒绝不改分区外哨兵、纵向 case 证据层。
- `python scripts/package.py`：exit 0；ZIP `release/canonrig-0.2.0.zip` SHA-256 以 ZIP 外置 `release/SHA256SUMS.txt` 为准，避免在包内嵌入自引用 hash。
- ZIP 解压到全新系统临时目录后运行解压目录内 `scripts/verify.py`：exit 0；再运行解压目录内 `scripts/partition_selftest.py`：exit 0；临时副本已删除。
- 旧名只读搜索（排除 release/evidence/ZIP/pyc）无命中。首次 `rg` 调用因本机 PATH 无 rg 失败；使用 PowerShell 逐文件只读搜索后结果为空。
- 首轮测试导入失败与一次错误使用源脚本的恢复检查均保留为失败证据，后续已修正/重跑；不计作 PASS。
- Worker 自测已完成；lead 独立复核：`python scripts/verify.py` exit 0（48 tests，1 skipped，0 failures/errors；9 zones PASS、score 100、mutation 9/9、promotion ACCEPT、分区 selftest 10/10）；从最终 ZIP 新目录恢复后包内 verify 与 partition selftest 均 exit 0。独立复核完成；Linux/macOS 动态执行、provider/GUI/容量/生产/部署均为 `NOT-RUN`。
- Worker验收人: `canonrig-implement`；独立验收人: `lead`。
- 独立复核命令：lead 在本地根执行 `python scripts/verify.py` exit 0；`python scripts/package.py` exit 0；最终 ZIP 在全新临时目录解压后，包内 `scripts/verify.py` 和 `scripts/partition_selftest.py` 均 exit 0。
- 最终 ZIP SHA-256：以 `release/SHA256SUMS.txt` 为准；lead 复打包 hash 稳定，随后从该 hash 对应的全新 ZIP 冷恢复复验通过。
- 验证运行中有预期负例 CLI 输出 `CANONRIG ERROR: manifest unreadable` 到 stderr；负例被拒绝，完整命令 exit 0，不影响其他断言。

## 2026-12-14 · 0.1.0 本地验收

- `python scripts/verify.py`：PASS，Python 3.11.9。
- unittest：48 tests，47 PASS，Windows 无 symlink 权限时 1 SKIP；其余路径穿越/ZIP limits/严格 manifest/规则/确定性/晋升均通过。
- 冻结治理 case：9 zones 全 PASS，score 100，hard gates PASS。
- 隔离 mutation：9/9 killed；源 snapshot 未变测试通过。
- promotion dry-run：ACCEPT；只生成 decision，无写回副作用。
- 机器证据：`evidence/final-acceptance.json`；人读证据：`evidence/FINAL-ACCEPTANCE.md`。
- NOT-RUN：真实 provider、GUI/人工键盘、容量/负载、生产/部署、网络服务、Linux/macOS 动态执行。

- 验收人: `<REVIEWER>`
- 日期: `<YYYY-MM-DD>`
- 对象/版本: `<SUBJECT>`
- 总状态: `NOT-RUN`

| 层级 | 命令或步骤 | 预期 | 实际 | 状态 |
|---|---|---|---|---|
| 静态 | `<COMMAND>` | 退出码 0 | `NOT-RUN` | `NOT-RUN` |

## 负例与回归

## 变更范围抽查

## 未验证边界

> 独立验收不得仅引用实现者的完成声明。
