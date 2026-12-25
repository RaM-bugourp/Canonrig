# Canonrig

CANONRIG 是一个离线、确定性的治理脚手架评估与持续优化基线。它把真实冷导出治理工作区建模为 **Case**，按 **Zone** 中稳定 ID 的规则评估；用隔离 **Mutation** 验证规则能否抓住反例；再以冻结样本、硬门禁、突变 kill rate 与不可退化政策决定候选是否可 **Promotion**。

它不是神经网络训练，不训练权重、不调用 LLM、不联网，也不会自动修改 Portable Workspace Framework 或任何样本。首版仅进化规则、模板和评估器的离线闭环。

```console
python -m canonrig validate cases/media-crossmodal/manifest.json
python -m canonrig evaluate cases/media-crossmodal/manifest.json --output examples/baseline.json
python -m canonrig mutate cases/media-crossmodal/manifest.json --output examples/mutations
python -m canonrig promote examples/baseline.json examples/candidate.json --policy policy/default-policy.json --output examples/promotion.json
python -m canonrig report examples/baseline.json --output examples/baseline.md
python scripts/verify.py
```

源码使用 `src/` 布局；仓库内 `sitecustomize.py` 只为源码 checkout 将 `src` 加入模块搜索路径，冷包不需要安装依赖。可复制环境档案见 `templates/ENVIRONMENT-PROFILE.md`，隔离冷启动验证为 `python scripts/partition_selftest.py`。只记录最小脱敏信息，未知事实保留 `UNKNOWN`。

状态严格为 `PASS/FAIL/BLOCKED/NOT-RUN/UNKNOWN`。总分只是摘要；任何 hard gate 失败都令结果 `FAIL`，`UNKNOWN` 和 `NOT-RUN` 不会自动变绿。样本治理工作区通过不代表其业务产品、provider、GUI、容量或生产通过。
