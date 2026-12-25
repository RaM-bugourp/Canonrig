# Canonrig 远端替换发布记录

- 用户指示：淘汰当前远端仓库内容，直接推送本地最新版本；README 一并更新。
- 目标：`RaM-bugourp/Canonrig`，`main`。
- 发布前只读 HEAD：`7c65a9f6ef6ccaee5feeff517e67dc125f5d5873`。
- 本地 source：原 `zone-harness-grid` 目录，已完成 Canonrig 0.2.0；该路径无 `.git`。
- 本地验收：48 tests，1 skipped，0 fail；9 zones PASS/100；mutation 9/9；profile partition 10/10；冷包恢复 verify/selftest exit 0。
- 最新 README：本地 `README.md`，发布时以该文件为准。
- 用户明确授权替换远端分支树。保留旧 HEAD 作为提交父历史与回滚锚点；推送使用 exact `--force-with-lease`，任何 HEAD 变化均停止。
- 目标树按本地发布 payload allowlist 构造；不上传 `release/zone-harness-grid-0.1.0.zip`、缓存或本机临时文件。
- 远端回读、工作流状态与摘要待执行后填入。
