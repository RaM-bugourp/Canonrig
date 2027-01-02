# Append-only Work Log

此文件只追加，不改写或删除既有条目。新条目写在文件末尾；事实、判断和未验证项应明确区分。

## Entry template

### YYYY-MM-DD — <简短主题>

- **请求/目标**：<PATH 或任务描述>
- **实际变更**：
- **验证命令与退出码**：
- **证据位置**：
- **限制 / NOT-RUN / 后续**：

### 2026-12-31 — 可复现工程基础升级落地

- **请求/目标**：按 `.workbench/plans/ENGINEERING-EVOLUTION.md` 落实可复现安装、固定依赖、Windows/Linux CI、官方测试与验收命令、全新 checkout 验证、字节与路径稳定性、开源设施，并以 `canonrig engineering init/check` 作为可复用框架。
- **实际变更**：
  - 安装：`pyproject.toml` 补 build backend、`requires-python == 3.11.9`、入口与模板 package-data；`requirements-{build,dev,security}.lock`；`scripts/bootstrap.py`。
  - 验证：`scripts/test.py`、`scripts/verify.py`、`scripts/fresh_checkout.py`、`scripts/package.py`、`scripts/check_bytes.py`。
  - 路径与字节：`src/canonrig/util.py` 严格相对路径与 NFC/casefold 比较键；`src/canonrig/snapshot.py` 成员预检、冲突与链接拒绝；`.gitattributes`、`.editorconfig`；`tests/test_portability.py`、`tests/test_bytes_policy.py`、`tests/test_engineering.py`。
  - 框架：`src/canonrig/engineering.py`、`src/canonrig/_templates/engineering/`、`tests/test_engineering_scaffold.py`、CLI `engineering` 子命令。
  - CI 与社区文件：`.github/workflows/{ci,security,release}.yml`、`.github/dependabot.yml`、issue/PR 模板、`.github/ACTION-PINS.md`、`LICENSE`、`CHANGELOG.md`、`CONTRIBUTING.md`、`SECURITY.md`。
  - 文档：`docs/ENGINEERING.md`、`docs/PROFILE-EVIDENCE.md`、README 安装与验收章节。
  - 既有 0.4 workflow 未提交改动保持原样，作为输入保留。
- **验证命令与退出码**：官方命令为 `python scripts/bootstrap.py`、`python scripts/test.py --coverage`、`python scripts/verify.py --output artifacts/acceptance`、`python scripts/package.py --check --output artifacts/package`、`python scripts/fresh_checkout.py --output artifacts/fresh-checkout`。历史运行：2026-12-29 候选树 `90ee3fd9` 的 `core.autocrlf=false` 链路各阶段退出 0；`fresh_checkout.py --ref HEAD` 退出 1，原因是已提交的 `fa51a06` 没有 `scripts/bootstrap.py`，属预期边界。本条写入时最终树的复跑尚未执行，其结果只记录在本地忽略的 `artifacts/` 和当轮交付报告中，这里不预先声明结论。
- **证据位置**：本地 `artifacts/` 与 `.venv/artifacts/`（Git 忽略）；本机盘点记录不进入仓库。
- **限制 / NOT-RUN / 后续**：未提交、未 push、未 tag、未发布；远端 Actions、CodeQL、pip-audit、Gitleaks `NOT-RUN`；Linux/macOS、Docker 与 HTTPS 部署 `NOT-RUN`；许可证仅覆盖本轮原创增量。后续按主题拆分提交后运行 `scripts/fresh_checkout.py --ref HEAD`。

### 2027-01-02 — 最终复跑、社区文件中文化与提交拆分

- **请求/目标**：对最终候选树复跑官方链路；把英文社区文件改为中文；按安装、路径、CI、脚手架、文档拆分为中文说明的提交，既有 0.4 本地改动单独成一次提交。
- **实际变更**：
  - `scripts/bootstrap.py` 与生成器模板的 pip 调用增加 `-X utf8`，避免中文 Windows 上 pip 日志乱码。
  - `docs/ENGINEERING.md` 补充项目内暂存目录、pip 缓存和默认输出位置。
  - `CHANGELOG.md`、`CONTRIBUTING.md`、`SECURITY.md`、`.github/ACTION-PINS.md` 与 issue/PR 模板改为中文；`LICENSE` 保留英文原文。
- **验证命令与退出码**（候选树 `e5537396`，Windows / CPython 3.11.9，2026-01-01 运行）：
  - `python scripts/bootstrap.py` 退出 0。
  - `python scripts/test.py --coverage` 退出 0：104 项测试、0 失败、0 错误、5 跳过，行覆盖率 82.2%。
  - `python scripts/verify.py --output artifacts/acceptance` 退出 0：7 个阶段全部 PASS，突变 9/9，字节策略 98 个文件 0 错误。
  - `python scripts/package.py --check` 退出 0：`canonrig-0.4.0.zip` SHA-256 为 `d0c811484554f4bbe303ebfa9e72c402e4157db712b2d70219189fca347ef5d3`（对应 `e5537396`），连续两次构建相同，解压后重打包逐字节一致。
  - `python scripts/fresh_checkout.py` 退出 0：`core.autocrlf=false` 与 `true` 的真实 checkout 各自完成安装、测试、验收和冷包恢复，两边 ZIP 相同；未创建提交，真实 index 未改动。
  - `canonrig engineering init/check` 在仓库外通过；生成的工程完成安装、4 项测试和验收。
- **证据位置**：本地 `artifacts/` 与 `.venv/artifacts/`（Git 忽略）。
- **限制 / NOT-RUN / 后续**：5 项跳过中 4 项因本机没有符号链接创建权限，1 项为需显式开启的联网集成。复跑时本机到大文件下载的链路不稳定，pip 的哈希校验拒绝了被截断的下载，安装验证使用了已校验的缓存。CLI 管道输出在非 UTF-8 区域设置下跟随系统代码页，尚未统一为 UTF-8。本条写入后的中文化文件和日志会改变树哈希，`--ref HEAD` 与远端 CI 的结论不在本条内声明，以提交后的实际运行记录为准。

### 2027-01-02 — 提交、变基、推送与首轮远端 CI

- **请求/目标**：按主题拆分为中文说明的提交，验证已提交版本，推送分支触发远端 CI。
- **实际变更**：
  - 八个提交：既有 0.4 改动、build、验证脚本、路径修复、CI 与字节策略、生成器、许可证与中文社区说明、文档。
  - 远端 `main`（`2a52465`）顶部两个提交与本地基线内容相同但哈希不同，八个提交据此变基到 `origin/main`，树保持 `b58d12e3` 不变。
  - 首轮远端 CI 之后把 Runner 镜像固定为 `ubuntu-24.04` / `windows-2025`（主 CI、安全、发布工作流和生成器模板）。
- **验证命令与退出码**：
  - 变基前对 `b5796bf`（树 `b58d12e3`）运行 `scripts/verify.py` 退出 0；`scripts/fresh_checkout.py --ref HEAD` 退出 0，`autocrlf=false` 与 `true` 各自完成安装、104 项测试、验收和冷包恢复，ZIP SHA-256 为 `21d75be1fef0193c281848d7cc10b992fb842dfafa2b1ae413e05ff3cc7ad1df`。
  - 变基后 HEAD 为 `8014437`（同一棵树），`scripts/verify.py` 再次退出 0。
  - 远端首轮（`8014437`）：Windows 作业全部步骤通过；CodeQL 与 Gitleaks 通过；Linux 作业和依赖审计在 `setup-python` 失败，原因是 `ubuntu-latest` 已指向 26.04，版本清单中没有该平台的 CPython 3.11.9。
- **证据位置**：GitHub Actions 的运行记录（`Engineering CI`、`Security checks`）；本地 `artifacts/fresh-head/`、`artifacts/acceptance-rebased/`。
- **限制 / NOT-RUN / 后续**：固定镜像之后的远端结果不在本条内声明，以 Actions 记录为准。未创建 PR、tag 或 release，远端 `main` 未改动。
- **踩坑**：本机全局 `core.autocrlf=true`。变基检出还没有 `.gitattributes` 的旧版本时，文本文件被写成 CRLF，随后被 `-text` 规则覆盖的路径显示为已修改并挡住提交；`git rebase --abort` 之后 28 个工作副本文件仍是 CRLF，而 `git status` 看起来是干净的。处理方式：用 `git -c core.autocrlf=false rebase ...`；出现 `w/crlf` 时删除这些文件，用 `git checkout-index --force -- <文件>` 恢复，再执行 `git add -u` 刷新索引，最后用 `scripts/check_bytes.py` 复核。

### 2027-01-02 — 第二轮远端 CI 与构建工具升级

- **请求/目标**：确认固定 Runner 镜像后的远端结果；处理依赖审计的发现。
- **实际变更**：
  - 第二轮远端 `Engineering CI` 在 `ubuntu-24.04` 与 `windows-2025` 上全部通过（`70d4f8a`）；CodeQL 与 Gitleaks 通过。
  - `dependency-audit` 报出 9 个已知漏洞：pip 25.1.1 有 6 个，setuptools 80.9.0 有 2 个，wheel 0.45.1 有 1 个。
  - 构建锁升级为 packaging 26.4、pip 26.3.1、setuptools 84.2.1、wheel 0.48.0，摘要取自 PyPI 发布元数据；packaging 是 wheel 0.48.0 新增的运行时依赖，版本和哈希与安全锁一致。`pyproject.toml` 的 build 依赖和生成器模板同步。coverage 7.8.2、pip-audit 2.9.0 与安全锁未改动。
- **验证命令与退出码**（Windows / CPython 3.11.9）：
  - `python scripts/bootstrap.py` 退出 0，实际装入 packaging 26.4、pip 26.3.1、setuptools 84.2.1、wheel 0.48.0。
  - `python scripts/test.py --coverage` 退出 0：104 项测试、0 失败、0 错误、5 跳过。
  - `python scripts/verify.py --output artifacts/acceptance-3` 退出 0：7 个阶段全部 PASS。
  - `python scripts/package.py --check` 退出 0：ZIP SHA-256 为 `dcd1b3318be4abbe051c4d621e3dac51710b60fddebb9c9073e111cc84b2411a`（对应提交前的候选树）。
  - `pip_audit -r requirements-build.lock --require-hashes` 退出 0：`No known vulnerabilities found`。
- **证据位置**：GitHub Actions 的运行记录；本地 `artifacts/acceptance-3/`、`artifacts/package-3/`、`artifacts/pip-audit-local.json`。
- **限制 / NOT-RUN / 后续**：升级之后的远端 CI 结果不在本条内声明，以 Actions 记录为准。审计只覆盖构建锁；开发锁中的 coverage 和安全锁中的 pip-audit 2.9.0 没有审计。依赖审计是定期任务，出现新漏洞时需要再次升级锁文件。
