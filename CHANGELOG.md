# 变更日志

## 未发布 — 可复现工程升级

- 新增 Python 3.11.9 的 bootstrap、带哈希锁的构建/开发/安全依赖、覆盖率入口、隔离的验收输出、确定性打包和全新 checkout 验证。
- 新增 Windows/Linux CI、Python CodeQL、独立的 pip-audit 任务、带固定发行包校验和的 Gitleaks，以及依赖更新配置。这些工作流定义不代表仓库安全设置或分支保护已启用，也不代表远端任务已经运行。
- 新增由 tag 触发的 release 工作流：只有在测试、验收、打包检查和全新 checkout 验证通过后，才发布 ZIP 与 SHA256SUMS。加入该工作流不会在本地创建 release、tag 或提交。
- 新增 issue/PR 模板、贡献与安全说明，以及仅覆盖原创工程增量的有限 MIT 授权；历史/上游材料和冻结案例明确排除在外。来源审计见 LICENSE。
- 新增针对候选源码文本的 LF/UTF-8 与可移植路径回归检查。冻结案例、原始字节合同、历史生成的示例和证据保持原有字节；本次升级不包含批量 Git 重新归一化。
- CI 显式固定 Runner 镜像（`ubuntu-24.04`、`windows-2025`），生成器模板同步修正。`ubuntu-latest` 已指向 26.04，setup-python 的版本清单中没有该平台的 CPython 3.11.9。
- 远端 pip-audit 在锁定的构建工具中报告 9 个已知漏洞（pip 6 个、setuptools 2 个、wheel 1 个）。构建锁升级到 pip 26.3.1、setuptools 84.2.1、wheel 0.48.0，摘要取自 PyPI 发布元数据；`pyproject.toml` 的 build 依赖和生成器模板同步更新。

## 既有本地 0.4.0 工作 — 不由本次升级发布

工程升级开始时，工作副本已把版本标识为 0.4.0，并包含未提交的 adapter/contract/workflow 加固、schema、模板、示例合同、测试和证据。这些改动属于既有的本地工作，不属于本次工程升级。它们的存在和既有的 PASS 文档不能证明已发布 0.4.0，也不能证明新 CI 已运行。原有的未提交改动已原样保留，并单独记录为一次提交。

## 0.3.0 — 历史基线

提交 ba833c9 记录 workflow 可靠性基线；随后的 fa51a06 对齐了 README 的发布说明。既有发布文件和历史验收证据仍只是具备原有范围的历史产物。

## 0.2.0 — 历史替换

提交 63d671b 用 Canonrig 0.2.0 替换了旧的工作区框架，包含治理案例和确定性发布产物。

## 更早的 Zone-Harness-Grid 历史

提交 7c65a9f 记录 Zone-Harness-Grid 1.1.0。更早的历史包含 Ram-AdminX 现场试用账号与工作区治理框架。旧框架的变更日志可通过 Git 历史查看：`7c65a9f:CHANGELOG.md`；其中的版本号描述的是该框架，不是新的 Canonrig 发布。
