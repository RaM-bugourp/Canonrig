# Canonrig 0.4.0

Canonrig 是一个离线、确定性的治理脚手架评估与持续优化基线。它把治理工作区冷导出的样本建模为 Case，按稳定 ID 的规则评估；用隔离 Mutation 检查规则能否抓住反例；再以冻结样本、硬门禁、突变 kill rate 与不可退化政策决定候选是否可以 Promotion。

## 定位与非目标

适合用于：

- 从治理工作区冷导出中建立可复查的 case、manifest、规则和证据；
- 在本地重复执行评估、突变、报告和晋升判断；
- 用 0.4.0 的 fixture-only workflow 检查合同字段、状态流转、输出 schema 和 journal 完整性。

明确的非目标：

- 不训练神经网络或模型权重，不调用 LLM，不联网；
- 不是真实 MCP client，不连接 MCP server，也不是通用 DAG 编排器；workflow runner 只按文件中 `steps` 的顺序执行 fixture；
- 不自动修改 Portable Workspace Framework、源快照、case 或其他项目；
- 不提供生产认证、部署、容量保证或安全绝对保证。

`PASS` 只表示已执行层级的本地证据通过。真实 provider/MCP、GUI、容量、部署和生产仍须单独取证。

## 安装与源码运行

官方可复现基线固定为 **CPython 3.11.9**，运行时依赖为空；构建和开发工具使用版本及 hash 锁。先在仓库根目录运行：

```sh
python scripts/bootstrap.py
```

Windows 使用 `.venv/Scripts/python.exe`，Linux 使用 `.venv/bin/python`。可激活虚拟环境后执行下文命令，也可直接使用解释器完整路径。

```sh
python -I -m canonrig --help
python scripts/test.py
python scripts/verify.py --output artifacts/acceptance
python scripts/fresh_checkout.py --output artifacts/fresh-checkout
python scripts/package.py --check --output artifacts/package
```

bootstrap 在新虚拟环境中构建并安装真实 wheel；首次下载锁定工具需要包索引或匹配缓存。fresh checkout 默认验证当前候选源码树；提交后及 CI 用 `--ref HEAD` 验证实际提交。完整步骤、字节契约和边界见 [工程工作流](docs/ENGINEERING.md)，六项优先级见 [工程演进计划](.workbench/plans/ENGINEERING-EVOLUTION.md)。

安装后的 `canonrig engineering init` 可生成同样具备安装、测试、验收和 Windows/Linux CI 的最小 Python 工程；`canonrig engineering check` 只读检查其工程基础。参数见 `canonrig engineering --help`。模板随 wheel 分发，可从仓库外使用。

## 五个 workflow 命令

下面五个命令都以仓库自带的只读 fixture 为输入。它们不会覆盖 tracked examples：输出写到临时目录；工作流文件只读。PowerShell 和 POSIX 的临时目录变量写法不同，先分别设置：

```powershell
# PowerShell
$work = Join-Path ([System.IO.Path]::GetTempPath()) ("canonrig-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $work | Out-Null
$case = "examples/issue-triage.workflow.json"
```

```sh
# POSIX shell
work="$(mktemp -d "${TMPDIR:-/tmp}/canonrig-XXXXXX")"
case="examples/issue-triage.workflow.json"
```

1. **validate：检查工作流结构与字段**

```powershell
python -m canonrig workflow validate $case
```

```sh
python3 -m canonrig workflow validate "$case"
```

预期 JSON 中有 `"status":"PASS"`、`"state":"VALIDATED"`。它检查 `canonrig.workflow/v1`、`DRAFT` 初始状态、step 必填字段、side effect、重试/idempotent 关系、输入 schema 和凭据字段。

2. **run：顺序执行 fixture 并写新的 append-only journal**

```powershell
python -m canonrig workflow run $case --journal (Join-Path $work "run.jsonl")
```

```sh
python3 -m canonrig workflow run "$case" --journal "$work/run.jsonl"
```

只读 fixture 的预期结果是 `SUCCEEDED`，且 `side_effect` 为 `none`。journal 目标必须不存在；若目标已存在，命令拒绝覆盖。`--write-scope --no-dry-run` 只影响声明为 `reversible-write` 的 fixture 门禁，见下文。

3. **replay：校验 journal 并重放摘要**

```powershell
python -m canonrig workflow replay (Join-Path $work "run.jsonl")
```

```sh
python3 -m canonrig workflow replay "$work/run.jsonl"
```

预期 `final_state` 为 `SUCCEEDED`。replay 会检查顺序、workflow correlation、run id、状态迁移、每条事件的 digest 以及 `prev_digest` 链；篡改、重排或截断都会返回错误。

4. **mutate：运行预设 workflow 反例并输出 mutation summary**

```powershell
python -m canonrig workflow mutate $case --output (Join-Path $work "mutations.json")
```

```sh
python3 -m canonrig workflow mutate "$case" --output "$work/mutations.json"
```

预设反例包括缺输入、坏输出、拒绝 scope、超时、非幂等重试、UNKNOWN 状态、非法迁移和 postcondition mismatch。输出是 JSON summary，不会修改输入 workflow；输出路径必须不存在，CLI 拒绝覆盖已有文件并以退出码 `2` 报错。

5. **promote：按 workflow mutation 门槛作决定**

```powershell
python -m canonrig workflow promote (Join-Path $work "mutations.json") --case $case --journal (Join-Path $work "run.jsonl")
Remove-Item -Recurse -Force $work
```

```sh
python3 -m canonrig workflow promote "$work/mutations.json" --case "$case" --journal "$work/run.jsonl"
rm -rf "$work"
```

当前实现要求 mutation 集合完整且一致、baseline 为 `SUCCEEDED`、四个关键 mutation 全部 kill，并且总体 kill rate `>=90%`；满足时输出 `"decision":"ACCEPT"`。Promotion 只返回决定，`side_effect` 为 `none`，不会写回规则或项目。

命令错误会写入 stderr，例如输入不存在、JSON 无法解析、schema 不匹配、journal 已存在或 journal 被篡改时会出现 `CANONRIG ERROR: ...`，CLI 退出码为 `2`。成功命令退出码为 `0`。

## Fixture runner 的确切语义

runner 读取一个 JSON workflow，解析每个 step 的独立合同后按数组顺序执行。FixtureAdapter 读取 `fixture.output`；ShadowAdapter 只序列化并比较冻结的 `fixture.request`/`response`。它不发现依赖、不并行、不调用外部工具、不发送网络请求，也不是真实 MCP client。

0.4 是 breaking local upgrade：step 只包含 `id`、规范相对 `contract_ref`、合同原始文件字节 SHA-256 `contract_digest`、`input`、冻结 `fixture` 和可选 `state`；0.3 内嵌合同字段不再接受。合同只能位于 case 目录或显式 `--contracts-root`；绝对路径、反斜杠、`.`/`..` 和任一路径段 symlink 均拒绝。

状态序列由 runner 记录为：`DRAFT -> VALIDATED -> READY -> RUNNING -> SUCCEEDED`。失败终态为 `FAILED`；写 scope 未满足时为 `BLOCKED`。状态集合还包括 `UNKNOWN` 作为字段语义中的不可接受状态：step 标为 `UNKNOWN` 会被拒绝，不能晋级为 PASS。

合同固定为 `canonrig.tool-contract/v1`。`side_effect` 只能是 `read`、`reversible-write` 或 `irreversible`；不可逆直接拒绝。前后置条件只支持点路径上的 `exists`/`equals`，不使用 `eval`。

## 合同字段与模板对应

建议从模板复制后填写，未知事实保留 `UNKNOWN`，未执行保留 `NOT-RUN`：

- [`templates/MCP-SERVER.md`](templates/MCP-SERVER.md)：server id/version、抽象 transport、tool contract 引用、scope、授权来源、redaction、claims boundary 和 collection status。不得填真实 endpoint 或凭据。
- [`templates/TOOL-CONTRACT.json`](templates/TOOL-CONTRACT.json)：`server`、`tool`、`input_schema`、`output_schema`、`side_effect`、`scope`、`timeout_ms`、`retry`、`idempotent`、`preconditions`、`postconditions`、`redaction`、`authorization`、`claims_boundary`。
- [`templates/WORKFLOW-CASE.json`](templates/WORKFLOW-CASE.json)：workflow 头部、按顺序的 contract refs、输入和冻结 fixture。模板的 `state: UNKNOWN` 是待填写占位。
- [`templates/ENVIRONMENT-PROFILE.md`](templates/ENVIRONMENT-PROFILE.md)：只记录最小环境事实、授权边界、命令和分层证据；它不授予扫描、写入、外发、提交或发布权限。

对应 JSON Schema 文件位于 [`schemas/`](schemas/)：`workflow-case.schema.json`、`tool-contract.schema.json`、`event.schema.json`、`workflow-run.schema.json`。运行时 schema 校验只支持 `type`、`required`、`properties`、`enum`、`const`、`items`、`additionalProperties`。schema 中任何其他关键字（包括 `$ref`、`oneOf`、`minItems`）都会被拒绝；未知 type、空 enum、无效 required/properties/items/additionalProperties 结构也会被拒绝，不会被静默忽略。

## 状态机、journal hash 链与 replay

step event 绑定 workflow/contract/input/request/response digest、adapter id/version 与可选 idempotency-key digest；state event 的这些字段为 null。replay 严格校验字段、状态轨迹、digest 链和 terminal digest。hash 没有外部签名或信任锚，不能阻止整体重写并重算。

journal 是 append-only：runner 只接受不存在的目标路径，不覆盖现有文件。replay 也会拒绝空 journal、缺少终态、非法迁移、关联 ID 不一致、摘要链不一致和结果中的凭据字段。

## scope、dry-run 与副作用限制

默认 `workflow run` 是 dry-run。可逆写要求 `--write-scope --no-dry-run`、合同 `idempotent=true` 和非空 `--idempotency-key`；journal 只保存 key digest。`workflow shadow` 等价于离线 shadow adapter。示例：`python -m canonrig workflow shadow examples/issue-triage.workflow.json --journal shadow.jsonl`。

`read` fixture 可在默认 dry-run 下运行；`irreversible` 永远被拒绝。workflow input、fixture（含 output）以及 journal 的 result/error 会递归检查嵌套对象与数组：键名匹配 `secret`、`token`、`password`、`api_key`、`credential` 或 `authorization` 等形状时拒绝；值扫描还覆盖私钥头、Bearer 凭据和常见 token/password 赋值等有限高置信模式，报错不回显对应值。这只是本地 guard，不是完整秘密扫描，也不构成安全保证；换一种编码、拆分或未覆盖格式仍可能漏过。请只记录最小脱敏事实；不要把 endpoint、账号、访问令牌、私钥、个人目录、客户数据或完整内部配置放入 workflow、journal、模板和报告。

## 旧 governance CLI：Case 评估流程

0.4.0 仍保留原有 manifest CLI。以下命令使用仓库已有 case，并把生成物放在临时目录；也可以把相对路径改为自己的冷导出 case。冷导出应先脱离活动项目和 local binding，再固定源 SHA-256、required files/sections/tasks/routes/status、forbidden patterns 与 expected mutations。

```powershell
$legacy = Join-Path ([System.IO.Path]::GetTempPath()) ("canonrig-legacy-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $legacy | Out-Null
python -m canonrig validate cases/media-crossmodal/manifest.json
python -m canonrig evaluate cases/media-crossmodal/manifest.json --output (Join-Path $legacy "baseline.json")
python -m canonrig mutate cases/media-crossmodal/manifest.json --output (Join-Path $legacy "mutations")
python -m canonrig promote examples/baseline-with-mutations.json examples/candidate.json --policy policy/default-policy.json --output (Join-Path $legacy "promotion.json")
python -m canonrig report (Join-Path $legacy "baseline.json") --output (Join-Path $legacy "baseline.md")
Remove-Item -Recurse -Force $legacy
```

POSIX 临时目录写法示例：

```sh
legacy="$(mktemp -d "${TMPDIR:-/tmp}/canonrig-legacy-XXXXXX")"
python3 -m canonrig validate cases/media-crossmodal/manifest.json
python3 -m canonrig evaluate cases/media-crossmodal/manifest.json --output "$legacy/baseline.json"
python3 -m canonrig mutate cases/media-crossmodal/manifest.json --output "$legacy/mutations"
python3 -m canonrig promote examples/baseline-with-mutations.json examples/candidate.json --policy policy/default-policy.json --output "$legacy/promotion.json"
python3 -m canonrig report "$legacy/baseline.json" --output "$legacy/baseline.md"
rm -rf "$legacy"
```

`promote` 是决定生成器：默认 policy 要求候选状态和 hard gates 通过、score 不低于 `90`、不低于 baseline，且 mutation kill rate 不低于 `1.0`；规则回归也会拒绝。它只生成 decision，不自动写回。

## 收集数据与隐私

收集表和 workflow 只应保留完成当前验收所需的最小、脱敏信息。未知就写 `UNKNOWN`，没有执行就写 `NOT-RUN`；不要根据示例、旧会话或当前机器猜测。分享前检查真实路径、内部 URL、账号、endpoint、secret、token、password、API key、私钥和客户资料，并将这些内容从 journal/result、环境档案、合同和报告中排除。

`docs/SECURITY.md` 还记录了冷导出 ZIP 的路径、重复成员、加密成员、symlink、解压上限及 local binding 等拒绝规则。它描述当前实现边界，不等于生产安全认证。

## 验收、证据与边界

完整本地验收入口：

```sh
python scripts/verify.py
```

当前验收在 `artifacts/acceptance` 保留机器结果和诊断，检查单测、字节策略、fixture workflow、mutation、promotion 与敏感信息 guard。它不覆盖 tracked examples 或历史 [`evidence/FINAL-ACCEPTANCE.md`](evidence/FINAL-ACCEPTANCE.md)。历史报告只说明当时源码和运行环境，不能替代本轮工程验收；测试数以本轮命令输出为准。

真实 MCP/provider、GUI/人工键盘、容量/负载与生产部署分别需要证据。Windows 本地命令通过不等于 Linux CI 通过；生成 CI 文件不等于远端运行成功。`NOT-RUN`、`UNKNOWN`、`BLOCKED` 和 `FAIL` 都不能写成 `PASS`。开源许可范围与第三方边界见 [LICENSE](LICENSE)，协作和发布流程见 [CONTRIBUTING](CONTRIBUTING.md)。

## 目录地图

| 目录/文件 | 用途 |
|---|---|
| `src/canonrig/` | CLI、workflow runner、manifest evaluator、mutation、promotion、report 和快照实现 |
| `examples/` | 可读的 workflow、baseline、candidate、mutation 和报告样例；示例命令不应覆盖它们 |
| `templates/` | MCP server、tool contract、workflow case、environment profile 收集模板 |
| `schemas/` | case、合同、event、workflow run 的 schema 描述 |
| `cases/` | 冷导出治理样本与 manifest；不要指向活动项目或 local binding |
| `policy/` | 默认 promotion policy |
| `scripts/verify.py` | 离线确定性验收入口，包含测试、fixture workflow 和敏感信息扫描 |
| `scripts/partition_selftest.py` | 模板复制、UNKNOWN、授权/分享审查和分区边界自测 |
| `docs/` | 概念、评分、采用、security 与训练闭环说明 |
| `.workbench/` | 项目计划、任务、路由、运行时事实、验收和记忆；其中未知事实按约定保留 |
| `release/` | 确定性发布包与外置 SHA256 清单；0.4.0 ZIP 由 `python scripts/package.py` 生成 |
