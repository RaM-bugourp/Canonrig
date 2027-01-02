# 贡献指南

可复现工程路径固定使用 Python 3.11.9。请从干净的 checkout 开始，使用官方 bootstrap，不要用全局的可编辑安装：

```console
python scripts/bootstrap.py
```

Linux 上使用 `.venv/bin/python`，Windows 上使用 `.venv/Scripts/python.exe`。下面用 `<venv-python>` 代表该解释器：

```console
<venv-python> scripts/test.py --coverage --output artifacts/tests
<venv-python> scripts/verify.py --output artifacts/acceptance
<venv-python> scripts/check_bytes.py --include-untracked
<venv-python> scripts/package.py --check --output artifacts/package
<venv-python> scripts/fresh_checkout.py --ref HEAD --output artifacts/fresh-checkout
```

`fresh_checkout.py --ref HEAD` 验证的是已提交的版本；处理未提交改动时去掉 `--ref`，验证的是当前候选树。报告统一放在 `artifacts/` 下，PR 中写明执行的命令、平台、解释器版本、结果，以及明确未运行（NOT-RUN）的范围。覆盖率只说明代码被执行过，不能证明在线服务或生产行为。

依赖分别放在带哈希锁的构建、开发、安全三个文件里。安装审计工具用 `python scripts/bootstrap.py --security`，然后运行 `<venv-python> -m pip_audit -r requirements-build.lock --require-hashes`。不要移除哈希，也不要使用未经校验的二进制下载。pip-audit 需要联网获取漏洞通告；审计失败或没有执行都不算干净结果。

源码保持 UTF-8 无 BOM、LF 换行。字节检查器读取 Git 跟踪的候选源码；`--include-untracked` 会把未被忽略的新文件也纳入暂存前的检查。解压的归档使用受限的源码根目录列表，或通过 `--manifest` 指定 SHA256SUMS 清单。检查器从不改写文件。大小写不敏感的路径冲突会在所有被选路径之间检查，包括二进制案例。原始字节合同、冻结案例、历史生成的示例/证据和旧的 `.workbench` 材料必须保持原有字节。不要为了让风格检查通过而批量执行 `git add --renormalize`、改写 fixture 或重新生成历史 JSON。确实要变更合同时，把摘要更新和来源审查作为单独的功能变更处理。

复用或贡献内容前请先阅读 LICENSE。新增工程材料的有限 MIT 授权不覆盖项目既有部分和上游案例。引入外部材料时记录来源和许可。源码 ZIP 可能包含被排除在授权外的 fixture，把它们打包进去不代表获得了其所有者的授权。不能因为仓库里存在 LICENSE 就宣称整个仓库是 MIT 许可。

CI 在 pull_request 上运行，不使用仓库密钥，也没有写权限。不要为了执行贡献者代码而改成 pull_request_target。Action 的引用必须是完整的提交 SHA；Runner 镜像显式固定版本，升级 Python 时先核对 `actions/python-versions` 清单里是否有对应平台的构建；工具压缩包必须固定版本并校验 SHA-256。合并前审查 Dependabot 对固定引用和锁文件的更新。

发布是一次明确的 GitHub 操作：由有权限的维护者推送经过审查、并与项目元数据一致的 `v*` tag。release 工作流会先运行自己的门禁，再创建带自动生成说明、ZIP 和 SHA256SUMS 的 GitHub Release；它不会创建提交或 tag。验证一项贡献不需要在本地发布，也不需要对外发布到网络。分发归档前，维护者必须审查被排除内容的再分发权限。
