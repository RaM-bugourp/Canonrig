# Canonrig 重构项目计划

## 元数据
- Owner: `Canonrig maintainer`
- 状态: `PASS`（本地离线重构与独立验收完成；公开远端替换发布待执行）
- 截至: `2026-12-25`

## 现状与事实源
- 入口当前为 `python -m canonrig`（Python 3.10+ 标准库）；统一验证 `python scripts/verify.py`。
- 冷启动参考材料及既有只读 case 由原档案记录；不将档案事实直接当成此项目运行证据。
- 本轮迁移 pyproject、src 包、CLI、schema 版本标识、文档、日志/注释及 release 名称。
- 未知项：Linux/macOS 动态行为、生产规模、真实 GUI/provider/外部服务均不在本轮验证范围。

## 目标 / 非目标
- 目标：将项目和 Python 包/CLI 改名 Canonrig；把冷启动模板融入为可复制用户环境档案表单；支持 OS/arch/shell/editor/lang/runtime/package/lockfile/container/tool commands/source refs/permissions/authorization/AC/evidence/share review；实现隔离冷启动验证脚本与小型纵向 case。
- 非目标：收真实路径、秘密、个人目录、完整仓库或全仓宿主扫描；安装依赖或生产认证；模板不能授予权限。

## 远端替换发布
- 目标仓库：`RaM-bugourp/Canonrig`，默认分支 `main`；发布前实读 HEAD `7c65a9f6ef6ccaee5feeff517e67dc125f5d5873`。
- 本地源原来不是 Git 工作树，且远端是不同布局的公开 1.1.0 规范版。用户 2026-12-25 明确要求淘汰原仓库并直接推送本地最新版本（含 README）。
- 发布方式：以精确远端 HEAD 为租约做替换；保存旧 HEAD 作为父历史或可恢复锚点。不得无条件覆盖并忽略发布前 HEAD 变化。
- 目标树以本地 Canonrig 0.2.0 项目 payload 为准，README 使用本地最新版本；不发布本机缓存、临时 evidence 或旧名 0.1.0 历史 ZIP。

## 路由与职责
- 主协调：lead，拆解、最终验收及发布核验。
- Worker：canonrig-implement，本地实现与验证。
- 独立验收：lead 在新临时目录复跑关键命令；worker 证据不等同独立通过。

## 阶段与 AC
| 阶段 | 交付物 | 可观察通过条件 | Owner |
|---|---|---|---|
| 规划 | bridge/plan/task/AC | 重构范围、非目标、隐私/授权冲突处理、状态与证据边界清楚 | maintainer |
| 产品改名 | Canonrig package/CLI/schema/docs | 主命名一致；旧名扫描仅允许明确历史/第三方/兼容说明 | implementer |
| 收集表单 | 可复制档案模板及分享审查 | 指定字段完整；UNKNOWN 不猜；无真实路径/秘密/目录收集项；权限与授权分离 | implementer |
| 冷启动分区 | selftest + isolated restore | 路径拒绝、UNKNOWN保留、秘密/本机绑定拦截、模板复制可完成；解压新目录验收0 | implementer |
| 纵向 case | 小型开发环境治理 case | 从复制表单到规划/任务/分层证据的链路可验证 | implementer |
| 总验收 | verify + partition + restore | 三项命令均 exit 0，失败历史保留 | lead |
| 远端替换 | main 指向新 Canonrig 版本 | 发布前HEAD租约匹配；README与本地一致；发布后API与源码抽查通过 | lead |

## 验证与回退
- 本地：项目根 `python scripts/verify.py`、partition selftest、隔离解压后包内 verify，均 exit 0。
- 远端：记录旧 HEAD 与提交树；发布后回读 main HEAD、README 和核心路径。若租约不匹配即停止。
- 正向：冻结 case PASS；负向：突变 kill；回归：baseline/candidate；集成：冷包恢复验证。
- 回退：旧 HEAD 保留为历史父提交与发布前记录；可按其 SHA 恢复。

## 授权与阻碍
- 用户已明确授权淘汰原仓库内容并推送当前本地 Canonrig 版本，包含 README 更新。
- 不读秘密；只使用当前 GitHub 认证上下文，不显示凭据。
- `NOT-RUN`：真实 provider、GUI、容量、生产、外部服务、跨平台动态测试。
