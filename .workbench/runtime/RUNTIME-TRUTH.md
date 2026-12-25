# Runtime Truth Record

- 记录时间: `2026-12-14T11:15:00+08:00`
- 记录人: `canonrig-architect`
- 环境: `Windows；Python 3.10+（实际版本由 FINAL-ACCEPTANCE 记录）`

| 项目 | 期望 | 实际 | 证据 | 失效条件 |
|---|---|---|---|---|
| 主协调路由 | lead | `lead` | delegation metadata | 新会话或配置变更 |
| Worker 路由 | coding agent | `gpt/gpt-5.6-sol` | session projection | 新任务或配置变更 |
| 审批状态 | no prompts | `disabled` | session runtime | 会话变化 |
| 文件权限 | 新根可写、两个源只读授权 | `danger-full-access capability; task authorization narrower` | session runtime + plan | 环境变化 |

冲突来源并列保留；静态配置不是运行时事实。
