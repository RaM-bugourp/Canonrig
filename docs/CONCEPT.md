# 概念模型

- **Zone**：治理能力域；首版固定 bootstrap、planning、routing、ownership、tasks、evidence、memory、portability/recovery、security。
- **Cell**：一个稳定规则 ID 对一个 case 的原子评估结果，含 severity、kind、status 和 evidence。
- **Grid**：多个 case × zone × rule 的结果集合。
- **Case**：冷导出的治理工作区 ZIP 或目录快照，加一份严格 manifest；不允许读取 local binding、秘密或活动工作区。
- **Mutation**：对隔离文本快照的单一可归因破坏，不修改原 case，绝不合成真实 secret。
- **Run**：输入摘要、规则版本、cells、zone 汇总和确定性结果的不可变记录。
- **Promotion**：比较 baseline/candidate run 与冻结 policy，只产出 decision，不覆盖框架或样本。

状态和证据分层：structural 是文件/段落/链接结构；behavioral 是任务与状态语义；external 是 provider、GUI、容量、生产等外部事实。样本结构 PASS 绝不传播成产品外部 PASS。
