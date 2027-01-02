# 技术栈与公开证据

技术栈声明要绑定公开源码、版本和可复查命令。这里提供维护规则及候选分类，不自动更改个人 Profile，也不以历史记忆代替当前公开仓库审查。

| 分类 | 候选内容 | 对外表述前的证据 |
|---|---|---|
| 公开项目已证明 | Django、DRF、Vue 3、TypeScript、Vite、SQLite、Python CLI、GitHub Pages | 公开仓库链接、commit、实际实现路径、安装/测试/发布结果；分别说明本人修改与上游部分 |
| 正在实验 | Agent governance、AI Provider、审计、mutation/replay | 已实现边界与 fixture/mock/真实服务分层，失败与未验证项；实验不能直接写生产经验 |
| 接触过但尚待公开项目证明 | React、Rust、Docker、Prometheus、Supabase、Cloudflare Pages | 独立实现、可复现运行或部署证据出现后再调整分类 |

以上分组沿用工程升级需求，用作保守维护起点。后续新增 Dockerfile、监控配置或 CI 文件本身不会自动提升分类；本地模拟备份恢复不证明公网部署，CodeQL 配置不证明安全审核完成。

建议每条能力保持以下最小记录：

```text
技术：
分类：公开实现 / 实验 / 接触
公开仓库与 commit：
本人实现范围与上游来源：
复现命令：
实际运行环境与结果：
NOT-RUN 与失效条件：
```

个人 Profile 更新应与真实提交和部署结果一起演进，保留审阅历史；不补造过去的 commits、Releases、使用人数或性能数字。
