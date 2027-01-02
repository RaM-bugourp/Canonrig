# Action 与扫描器的固定引用

下列引用是在工程升级期间通过 GitHub API 解析得到的。每个工作流都使用不可变的提交，并注明来源版本以便审查。版本标签本身不会作为可执行的 action 引用。

| 依赖 | 解析到的引用 | 提交 / SHA-256 |
| --- | --- | --- |
| actions/checkout | v4.2.2 | `11bd71901bbe5b1630ceea73d27597364c9af683` |
| actions/setup-python | v5.6.0 | `a26af69be951a213d495a4c3e4e4022e16d87065` |
| actions/upload-artifact | v4.6.2 | `ea165f8d65b6e75b540449e92b4886f43607fa02` |
| actions/download-artifact | v4.3.0 | `d3f86a106a0bac45b974a628896c90dbdf5c8093` |
| github/codeql-action | v3，经 API 解析 | `6c5e0c29fc5fd9142d11e4ec66d615dd8aeeb0fc` |
| Gitleaks Linux x64 tar.gz | v8.30.1 官方发行资产 | `551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb` |

Action 引用通过 `gh api repos/OWNER/REPO/git/ref/tags/TAG` 查询。Gitleaks 的摘要是 `repos/gitleaks/gitleaks/releases/tags/v8.30.1` 官方 release API 中 `gitleaks_8.30.1_linux_x64.tar.gz` 资产的 `digest` 字段。CI 在解压或执行下载的程序之前先校验这个固定摘要；下载失败或摘要不一致都会让任务失败，不会回退到未经校验的可执行文件。

本机当时无法下载 Gitleaks 8.24.3 的校验文件，因此选择了 API 响应中带官方 SHA-256 的 8.30.1。固定后的工作流不依赖会变动的“最新发行版”响应。

更新固定引用时，先审查上游变更，重新解析完整的提交或资产摘要，更新本记录，并运行工作流校验。Dependabot 覆盖 pip 和 github-actions 两个生态；维护者还必须重新生成并审查单独的哈希锁文件和显式固定的扫描器压缩包。

## Runner 镜像

工作流显式使用 `ubuntu-24.04` 和 `windows-2025`，不使用 `*-latest`。2027-01-02 的首次远端运行中，`ubuntu-latest` 已指向 Ubuntu 26.04，而 actions/setup-python 的版本清单里 CPython 3.11.9 只有 20.04、22.04 和 24.04 的构建，Linux 作业因此在 `setup-python` 步骤失败。升级 Python 版本或镜像之前，先到 `actions/python-versions` 的 `versions-manifest.json` 核对对应平台的构建是否存在；发布工作流按 `engineering-ubuntu-24.04` 这个名称下载产物，改名时需要同步。

这些只是配置和来源记录，不代表 GitHub Actions 已经运行，也不代表仓库的 secret scanning / push protection 已启用。
