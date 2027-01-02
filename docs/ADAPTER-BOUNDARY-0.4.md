# Adapter Boundary 0.4

0.4 把 Tool Contract 从 workflow step 拆出。step 保存规范相对 `contract_ref`、合同原始文件字节 SHA-256、输入和冻结 fixture。loader 限制引用在 case 目录或显式 contracts root，逐段拒绝 symlink、绝对路径、反斜杠和 `..`。这是 breaking local migration，不提供 0.3 legacy mode。

runner 只顺序执行。FixtureAdapter 从 fixture 读取输出；ShadowAdapter 对冻结 request/response 做规范 JSON 序列化与摘要比较。两者没有网络、subprocess、真实 MCP 或外部写入口。

合同固定 `canonrig.tool-contract/v1`。可逆写要求 write scope、no-dry-run、`idempotent=true` 和非空 key；日志仅留 key digest。不可逆拒绝。条件仅白名单 `path` + `exists|equals`。timeout 由 fixture 模拟并按合同阈值映射。

稳定错误码：`TIMEOUT`、`INPUT_INVALID`、`OUTPUT_INVALID`、`SCOPE_DENIED`、`PRECONDITION_FAILED`、`POSTCONDITION_FAILED`、`FIXTURE_ERROR`、`CONTRACT_MISMATCH`、`IDEMPOTENCY_REQUIRED`、`SHADOW_MISMATCH`。

journal 绑定 workflow、contract、adapter、request/response 和 terminal digest。mutation summary 绑定 workflow digest、所有合同 digest、adapter identity 和 baseline terminal digest；每项 evidence digest 可重算。promotion fail-closed 检查 provenance、baseline SUCCEEDED、critical kill 与 kill rate。hash 没有外部信任锚，不宣称抵抗整体重签。

真实 MCP/provider、网络服务、生产写入、外部授权系统、GUI、容量/负载、Linux/macOS 动态执行均 **NOT-RUN**。
