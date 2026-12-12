---
name: product-stress-test
description: 对可运行产品、Web UI、组件和业务流程做证据驱动的异常路径、边界及上线前压力质检；不用于纯设计评价或未授权生产攻击。
---

# product-stress-test

## 执行
- 锁定真实版本、运行入口、验收目标、可测试环境和禁止副作用。启动应用并完成关键用户路径；只用实际组件、现有样式和隔离数据。
- 按适用性选择用例：加载/错误/空值/权限拒绝/断网；长文本/大数/缺图/小屏；重复提交/中断恢复/并发/大数据；隔离环境内的授权校验、输入校验和限流。不得对生产系统进行破坏性或负载测试。
- 记录每个用例的输入、期望、真实观察、截图/日志/退出码、复现步骤、影响及严重度；未运行与不适用分开，审美偏好不算缺陷。
- 仅修复确认且授权的缺陷；同一失败路径复测，并复跑核心正常路径，检查性能和功能回归。依赖环境不具备时报告实际阻塞，不冒充浏览器验收。
## 验收
真实用户流程可完成；异常状态可理解且可恢复；无新增关键回归；剩余风险按影响排序。
来源：[正常路径债务](https://copybook.page/t/fix-happy-path-debt-across-your-app)、[组件压力测试](https://copybook.page/t/stress-test-a-component-in-every-state)、[上线前破坏测试](https://copybook.page/t/send-4-subagents-to-break-your-app-before-shipping)。
