# 可复现工程工作流

Canonrig 的工程基础采用 CPython 3.11.9。运行时代码使用标准库；构建、测试覆盖率与依赖审计工具使用精确版本及 SHA-256 锁。这里的可复现指相同源码、锁和受支持解释器能重新安装并得到可复查的验证结果；不保证不同操作系统的 wheel 或解释器二进制相同。

## 从零安装

先安装官方 CPython 3.11.9 和 Git，然后在仓库根目录执行：

```sh
python scripts/bootstrap.py
```

bootstrap 在项目 `.venv` 中安装锁定工具，构建真实 wheel 并安装。首次安装需要能够访问包索引或已准备的匹配 wheel 缓存。不要依赖系统 site-packages、全局 PYTHONPATH 或源码目录的 sitecustomize 作为安装成功的证据。

安装和验证使用的临时目录与 pip 缓存放在项目内 `artifacts/tmp`（已被 Git 忽略），不依赖用户临时目录；需要时用环境变量 `CANONRIG_SCRATCH` 指向另一个可写目录。pip 固定以 UTF-8 输出，日志不受系统代码页影响。

Windows 后续使用 `.venv/Scripts/python.exe`；Linux 使用 `.venv/bin/python`。下面以 `python` 表示该虚拟环境的解释器，可以直接用完整路径运行，无需激活 shell。

```sh
python scripts/test.py
python scripts/test.py --coverage --output artifacts/tests
python scripts/verify.py --output artifacts/acceptance
```

`test.py` 是官方测试入口。`verify.py` 是官方验收入口，运行已定义的本地样例和门禁。验收输出写入 artifacts，不重新生成 tracked examples 或历史 evidence。失败必须返回非零，并指明失败阶段；诊断和结果保留在本轮输出目录。

默认输出位置：bootstrap、test、package 和 fresh-checkout 写入 `.venv/artifacts/<阶段>`，`verify.py` 写入 `artifacts/acceptance`；都可以用 `--output` 改到其他专用目录。这些目录都在 Git 忽略范围内，验证不会改动 tracked 文件。

## 全新 Git checkout 与冷包恢复

```sh
python scripts/fresh_checkout.py --output artifacts/fresh-checkout
python scripts/package.py --check --output artifacts/package
```

开发树默认验证当前 tracked 文件与未忽略的新文件组成的候选 Git tree。临时 index 不改变真实 index；候选 tree 不等于 HEAD，也没有创建可公开引用的提交。它分别用 `core.autocrlf=true` 和 `false` 执行真实 checkout，在新虚拟环境中安装、测试、验收和冷包恢复。

提交完成后及 CI 使用：

```sh
python scripts/fresh_checkout.py --ref HEAD --output artifacts/fresh-checkout
```

只有该模式通过，才证明所指提交能从零重现。未提交的修复不会进入 `--ref HEAD` 的范围。报告中的 ref/tree 和命令结论需要一起保存。

package 对相同输入构建两次并比较字节，固定 ZIP 元数据与路径排序。`--check` 还在新目录解压、安装并验收。发布资产是本次输出的 ZIP 与对应 SHA256SUMS；历史 `release/` 文件不作为本次输出。SHA-256 在这里用于文件完整性比对，不提供发布者签名或供应链信任证明。

## 字节与路径契约

- 普通源码和文档使用 UTF-8 无 BOM、LF；编辑器和 Git 属性同时声明规则。
- 带 digest 的合同、冻结快照和 vendor 材料按原始字节验证。不能靠换行归一化让 hash 检查通过；需要变更时作为单独、可审阅的数据迁移。
- manifest 与 ZIP 内路径使用规范 POSIX 相对路径。拒绝绝对路径、drive/UNC、反斜线、`.`/`..`、Windows 别名和有歧义路径。临时工作目录和用户传入的输出路径与 manifest 内路径的角色不同。
- ZIP 提取前校验成员；拒绝链接、路径逃逸及跨平台命名冲突。冻结 ZIP 的内容不会因为升级而自动重封。
- 测试至少覆盖空格、Unicode、不同 cwd、非法路径和两种 autocrlf；权限不允许的符号链接用例必须显示 skip，不能当作已验证。

## 让新项目采用同一套基础

安装后的 Canonrig 提供 `engineering init` 和只读 `engineering check`。完整参数见 `canonrig engineering --help`；生成器以不存在的新目录为目标，不覆盖已有项目。

生成的最小 Python 工程包含真实包、单测、固定解释器、构建锁、安装与验收脚本、Windows/Linux CI 和字节策略。模板随安装包分发，必须在仓库外也能工作。为 Django/Vue 等现有项目采用时，保留业务测试和迁移入口，逐步接入其真实依赖与平台矩阵。

`engineering check` 只检查静态工程基础。它不执行被检查目录中的命令，也不能证明业务测试、依赖安全、生产部署或许可证审核已经完成。

## CI 与发布

GitHub Actions 在 Windows/Linux 上固定 Python 版本，运行安装、测试覆盖率、验收、全新 checkout 和冷包验证。动作固定为 commit SHA；Runner 镜像显式使用 `ubuntu-24.04` 和 `windows-2025`，不使用 `*-latest`：`ubuntu-latest` 已指向 26.04，而 CPython 3.11.9 没有该平台的 setup-python 构建。依赖更新通过可审阅 PR 进入。CodeQL、依赖审计与秘密扫描各自有独立结果。

失败日志和覆盖率通过 artifact 上传。生成工作流文件不意味着远端已成功运行；仓库级 secret scanning、push protection、required checks 与分支保护必须在 GitHub 上实际检查。公开仓库不要上传本机扫描清单、环境变量、SQLite、账号、令牌或部署备份。

release workflow 只在明确创建版本 tag 后发布，并先通过测试、验收及包恢复门禁。release notes 自动生成，资产为该流水线产生的 ZIP 与摘要。本轮本地升级不自动 commit、push、tag 或创建 GitHub Release。
