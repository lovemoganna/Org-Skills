---
name: state-machine-auditor
description: 审计工作流、交易处理、Agent 恢复和产品状态机的合法转换、幂等、证据门禁与并发异常；默认只读，修复须在授权范围内。
---

# state-machine-auditor

## 流程
1. 从真实规范、代码、持久化记录、调用方提取状态、事件、转换、前置条件、终态、重试和补偿。区别预期规范与当前实现；禁止用想象图代替代码证据。
2. 建立转换表 from/action/to/guard/evidence/owner；检查越级完成、非法回退、丢失回执、重复事件、重复业务写入、跨实体干扰、恢复和并发竞争。事件顺序依赖可信序号或事务记录，时间戳不足时标未知。
3. 从真实 trace 重放可疑路径；在隔离环境构造原失败及正常路径，实际运行测试。针对生产副作用只读或隔离，不重放真实金融操作。
4. 修复只涉及有证据的缺陷；独立核对原失败、历史通过和新泛化路径。需要图时调用 plantuml-diagram-engine，但图本身不是验证。
## 辅助检查
使用 ../loop-engineering-meta/scripts/quality_contracts.js 的 transition 模式：输入 JSON {spec,events}，spec 含 states、initial、edges（from/action/to、requires_evidence、requires_operation）；events 含 id/entity/from/to/action，必要时 evidence_ref/operation_id。按提供顺序检查同一实体的状态及全局业务操作 ID；空轨迹返回 missing_trace，不得当作通过。合法轨迹前缀也不等于完成，必须另核对期望终态及业务覆盖；只适用于从共同初始态开始的完整轨迹、一次性 operation ID。片段日志先补基线或标未知；不能证明并发原子性、实际授权或外部证据真实性。
## 验收
真实路径与证据、可复现缺陷、修复前后、未测并发/恢复场景。若没有运行环境，只输出审计发现而非修复完成。
来源：[State machine check](https://copybook.page/t/state-machine-check-for-wrong-transitions)。
