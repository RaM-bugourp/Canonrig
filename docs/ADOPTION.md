# 采用

1. 从治理工作区的冷导出 ZIP 建 case；不要指向活动项目或 local binding。
2. 写 manifest 并固定源 SHA-256、required files/sections/tasks/routes/status、forbidden patterns 和 expected mutations。
3. 冻结 policy 后运行 evaluate/mutate。
4. 将候选与 baseline 比较；人工审阅 decision 后另行决定是否采纳。

首版不提供自动写回、联网服务、CI 托管或生产认证。跨平台动态执行为 NOT-RUN，直到真实证据存在。
