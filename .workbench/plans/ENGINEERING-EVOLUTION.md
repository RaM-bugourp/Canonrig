# 工程基础演进计划

本轮目标是把可复现安装、验证和交付实现为可执行工程能力。既有 0.4 workflow 改动作为输入保留；本轮不重新包装其作者或完成时间，不重写历史，不自动提交或发布。

## 事实与边界

- 当前主工作树是 Canonrig 的独立 Git 仓库；旧 zone-harness-grid、portable-workspace-framework 和 review 副本是历史来源，不同步修改。
- 原始 HEAD 是 `fa51a06`，已有 0.4 未提交源码与文档。本轮在 `chore/reproducible-engineering` 分支叠加升级。
- 原 pyproject 无明确 build backend；源码运行依赖 PYTHONPATH/sitecustomize；原 verify 会写 tracked examples/evidence；缺 CI、锁文件、换行策略及包安装验收。
- 运行环境 Windows / CPython 3.11.9；Docker CLI 存在但 Linux Engine 不可达，WSL 列表只有 docker-desktop。GitHub API 间歇 EOF/TLS 超时。配置文件不能替代远端成功运行记录。
- 验证区分：源码单测、真实 wheel 安装、离线验收、全新 Git checkout、ZIP 冷恢复、Windows/Linux CI、真实部署。每项单独出结论。
- ram-admin 的工程升级在独立 Git 副本中实施，原开发根保持只读；副本位置记录在本机盘点文件，不进入公开仓库。

## 六项优先级

| 优先级 | 工程结果 | 可复查验收 | 本轮边界 |
|---|---|---|---|
| P1 可复现核心 | 固定 CPython 3.11.9、构建与开发依赖 hash 锁、bootstrap、新 venv wheel 安装、官方 test/verify、Windows/Linux CI、fresh checkout | 仓库外 `python -I -m canonrig --help`；test/verify 退出 0；候选 Git tree 的 autocrlf=true/false 新 checkout 各自安装验收 | 本地候选树不是已提交 HEAD；远端 CI 须推送后观察 |
| P2 字节与路径 | LF/UTF-8 策略；冻结 hash 材料保留原始字节；严格相对路径及 ZIP 解压；确定性包；临时输出隔离 | 非法路径/ZIP 反例失败；冻结案例不变；双构建字节相同；新 checkout 无源码漂移 | 不批量改写 frozen case、vendor 或历史证据 |
| P3 正常演进历史 | 按安装、路径、CI、脚手架、文档组织可审阅改动；CHANGELOG 记录未发布升级；发布流水线 | diff 可解释；未来提交逐项验证后形成真实历史 | 本轮未获提交、push、tag、发布指令，不伪造历史，不把未提交代码写成 release |
| P4 部署闭环 | ram-admin 在独立副本固定 CPython/Node 与依赖锁，增加 bootstrap/test/acceptance、CI、健康与就绪探针、SQLite 单机 Compose、Caddy 入口和备份恢复说明 | 本机 Windows：迁移漂移检查、后端测试、探针、合成数据 WAL 备份恢复、前端构建、Compose 配置解析 | 没有运行中的 Docker Engine/公网主机与域名，容器、HTTPS、Linux CI 和浏览器均为 `NOT-RUN`；只覆盖单机 SQLite 边界 |
| P5 可信 Profile | 以公开代码证据区分已证明、实验、仅接触；随模板交付证据字段 | 每项能力有仓库/commit/命令/结论，未执行显式保留 | 不自动修改个人远端 Profile，不以配置或本地测试证明生产经验 |
| P6 开源设施 | 许可证边界、CHANGELOG、CONTRIBUTING、SECURITY、issue/PR 模板、依赖扫描、CodeQL、secret 扫描、覆盖率和 release 资产流水线 | YAML/锁/命令本地核验；发布从成功门禁产生 ZIP 与 SHA256SUMS | 仓库级 secret scanning、保护规则等需 GitHub 设置和权限；许可证不扩展第三方权利 |

## 进入 Canonrig 的方式

1. Canonrig 自身先使用固定安装和验证链路，生成物写入 ignored artifacts。
2. CLI 提供 `engineering init` 生成可安装、可测试、带平台 CI 的最小 Python 工程；`engineering check` 静态检查现有目录的基础配置。
3. 模板随 wheel 和冷恢复 ZIP 分发；安装后从仓库外验证生成工程，避免仅源码目录可用。
4. 不执行被检查项目的任意命令；不把 scaffold check 的 PASS 当成业务或部署验收。ram-admin 的 Django/Vue/迁移契约独立处理。

## 分工与验证

- 安装/验证 worker：build backend、hash 锁、bootstrap/test/verify/package/fresh checkout。
- 可移植性 worker：相对路径、manifest、snapshot ZIP 与正反测试。
- CI/开源 worker：GitHub Actions、字节门禁、社区文件。
- 框架 worker：可安装模板与 engineering init/check。
- ram-admin worker：权威根盘点、可复现基础与部署边界。
- 主协调：记忆与工作区盘点、计划/桥接、文档、独立命令复跑及最终边界。

验收失败先保留失败输出，修复后记录新运行，不用历史 PASS 覆盖当前失败。最终交付记录实际命令、退出码、测试数、候选 tree、包摘要与未验证项。

## 落地结果（截至 2027-01-02）

- Canonrig：安装、测试、验收、确定性打包、全新 checkout、字节门禁、生成器、CI 和社区文件已按主题拆分为本地提交，既有 0.4 本地改动单独成一次提交；尚未发布。历史运行和证据边界见 `.workbench/memory/LOG.md` 与 `.workbench/memory/projects/PROJECT.md`。
- ram-admin：独立副本完成本机 Windows 终验；原开发根的 368 个来源文件经复核未变。容器、HTTPS、Linux CI 和浏览器未运行。
- 两个项目的远端 CI、发布、仓库设置都未验证。Canonrig 的 `LICENSE` 只覆盖本轮原创工程增量；ram-admin 副本没有许可证文件。
