# 规划桥

当前没有旧 CANONRIG 规划。首版从 Portable Workspace Framework 1.0.1 的稳定原则冷启动：环境优先、证据优先、未知不猜、不建立第二事实源、默认拒绝覆盖。

只读桥接对象：

1. `portable-workspace-framework`：规范种子与 reference case，只读取 1.0.1 冷包。
2. `media-crossmodal-search-workspace`：真实治理层 case，只读取 0.1.0 冷包；它不能证明原产品 provider、GUI、容量或生产状态。

评估口径在候选改进前冻结于 `policy/default-policy.json` 和稳定规则 ID。规则/模板/评估器的候选变化必须先过冻结 case、硬门禁、突变 kill rate 与不可退化检查；只输出 decision，不自动写回种子。

## 2026-12-25 · Canonrig 端到端重构桥接

- 现状：项目是 Python 3.10+ 标准库离线评估 CLI；入口 `python -m canonrig`，总验收 `python scripts/verify.py`。产品源码、文档、schema、测试、样例和打包器含旧项目/包名。准确范围以本轮仓库文件观察为准。
- 目标：统一用户可见名称为 Canonrig，提供可复制、最小化、可审阅的开发环境档案与表单；增加安全隔离的冷启动分区验证及小型纵向开发 case。
- 非目标：联网、安装、Git 写操作、远端发布或 push；收集真实路径/秘密/账号/个人目录；全仓环境扫描；自动授予工具权限；绕过已有授权规则。
- 模板冲突处理：本轮任务明确允许本地改写并禁止提问审批，因此模板中“等待确认”不能成为工作流阻断。保留隐私最小化、UNKNOWN 不猜、事实来源、技术权限与任务授权区分、可撤销外部动作透明记录等约束。
- 兼容策略：包名、CLI、schema 新主标识用 `canonrig`；不保留旧名兼容入口，以免残留产品名和双入口歧义。迁移历史/第三方材料/必要说明可保留并须在旧名扫描中逐项列明。
- 验收：阶段 AC 和命令见 `PROJECT-PLAN.md`；冻结实现以 `python scripts/verify.py`、partition selftest、隔离 ZIP 恢复三条证据闭环。
