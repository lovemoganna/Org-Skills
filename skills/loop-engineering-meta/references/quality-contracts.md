# 质量记录契约校验器（受限工程工具）

独立、只读的 JSON 记录检查工具；Node.js 18+，无第三方依赖，不调用网络、模型或连接器。不改变 Skill 默认路由，不授权写入、合并或部署。

从仓库根目录执行：

```sh
node skills/loop-engineering-meta/scripts/quality_contracts.js history INPUT.json
node skills/loop-engineering-meta/scripts/quality_contracts.js transition INPUT.json
node skills/loop-engineering-meta/scripts/quality_contracts.js pr INPUT.json
node skills/loop-engineering-meta/tests/check_quality_contracts.js
```

- history：输入记录数组；每条包含 run_id、task_id、skill_ref、source_ref、kind、outcome、mechanism、failure_evidence。仅筛选实际失败记录的重复机制候选；同周期重试不算独立任务；未知版本如实标记。REVIEW_CANDIDATE 不是因果证明，excluded 不是通过。该模式无发布通过语义。
- transition：输入 {spec, events}；spec 包含 states、initial、edges；edge 包含 from、to、action、requires_evidence、requires_operation；event 包含 id、entity、from、to、action 及按门禁需要的 evidence_ref、operation_id。校验声明轨迹的一致性；空轨迹失败，合法前缀不代表期望终态或业务完成。
- pr：输入 {expected, receipt}；两者包含 head_sha、base_sha、gate_id；expected.required_checks 为非空唯一 ID 数组；receipt 包含 evidence_ref 和 checks（每项 id、status、evidence_ref）。调用者必须冻结实际验收范围、独立核实来源和当前提交；字符串非空不证明证据真实性。仅检查 CI 不代表通过独立审查或生产验收。
- CLI：校验结果 JSON；退出码 0 表示脚本成功返回（history 仅成功筛选），1 表示校验拒绝，2 表示输入或运行错误。不得将退出码当成业务验收证据。

范围证据：[原候选 PR #138](https://github.com/lovemoganna/Org-Skills/pull/138#issuecomment-7257435120) 的真实历史门禁对照和 [拆分检查点](https://github.com/lovemoganna/Org-Skills/pull/138#issuecomment-7257489263)。工程代码与测试复用原候选固定提交 ae5179bbe490beb3940abe27a9ff6a462ef4942e，不宣称独立 Agent A/B、行为型 Skill 成熟或生产宿主可用。现有 CI 入口包含 24 项合成契约检查。回退：撤销本次独立 PR，无持久数据或默认路由迁移。
