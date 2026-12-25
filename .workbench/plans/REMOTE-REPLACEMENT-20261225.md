# Canonrig 远端替换发布记录

- 用户指示：淘汰当前远端仓库内容，直接推送本地最新版本；README 一并更新。
- 目标：`RaM-bugourp/Canonrig`，`main`。
- 发布前只读 HEAD：`7c65a9f6ef6ccaee5feeff517e67dc125f5d5873`。
- 本地 source：原 `zone-harness-grid` 目录，已完成 Canonrig 0.2.0；该路径无 `.git`。
- 本地验收：48 tests，1 skipped，0 fail；9 zones PASS/100；mutation 9/9；profile partition 10/10；冷包恢复 verify/selftest exit 0。
- 最新 README：本地 `README.md`，发布时以该文件为准。
- 用户明确授权替换远端分支树。保留旧 HEAD 作为提交父历史与回滚锚点；推送使用 exact `--force-with-lease`，任何 HEAD 变化均停止。
- 目标树按本地发布 payload allowlist 构造；不上传 `release/zone-harness-grid-0.1.0.zip`、缓存或本机临时文件。
- 发布结果：`main` 已更新为 `63d671b610b804e9e8442a998294308c84b981b4`，父提交精确为发布前 `7c65a9f6ef6ccaee5feeff517e67dc125f5d5873`。lease push 成功。
- GitHub API 回读：README blob `1e73f3f741587c084299e92e856ef07fed328996`，远端正文与本地 README UTF-8 内容逐字一致（1686 bytes）；递归 tree 95 项、未截断，旧 `WORKSPACE-MODES.md` / `scripts/workspace.py` / `templates/WORKSPACE-MODE.md` 命中 0；核心入口、表单、分区脚本、ZIP 均存在。
- 最终提交树不含 `__pycache__`/`.pyc`；旧 `release/zone-harness-grid-0.1.0.zip` 未发布。发布副本 `git diff-tree --check` 通过，替换树 `scripts/verify.py` exit 0（48 tests，1 skipped）。
- GitHub Actions：`gh run list --limit 5` 返回空数组；该仓库当前未观察到自动工作流运行。
- 后续 V1 工作模式增补：新增 `docs/DEFAULT-WORK-MODE-V1.md`；README 与 `.workbench/START-HERE.md` 增加入口链接。只依据设备级 AGENTS、父会话提供的长期记忆摘要和 Canonrig 既有文档；完整旧记忆文本有编码损坏，未从中推断额外规则。工作副本验收 `python scripts/verify.py` exit 0，48 tests/1 skipped，README/新文档敏感路径与凭据形状审查 0 命中。
