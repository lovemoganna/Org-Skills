# 历史回测与故障约束固化（候选模块）
来源：[历史回测](https://copybook.page/t/backtest-a-skill-against-your-past-sessions)、[重复错误工程化](https://copybook.page/t/turn-repeat-agent-mistakes-into-lint-rules)。采用机制，不复制原提示。
## 历史回测
1. 固定 Skill 版本、任务族、时间窗口和纳入条件；从获准历史记录读取原任务、真实产物、工具回执、人工纠正。保留成功、失败、未知和反例；样本不足就标明，不构造历史。
2. 比较书面流程与实际行为，逐条指出证据、偏差、影响、竞争解释。重试同一任务不是多个独立样本。周期任务的 task_id 指独立调度周期/业务请求（同周期重试保持同 ID），不是固定 automation ID；不同周期应有不同可追溯 ID。业务结果由原验收定义，调度 completed 或质检记录已验证不是业务 PASS；部署 Skill 版本不明时记 UNKNOWN，不能归责到某个 Skill 版本。不同任务至少两例只触发审查，不证明相同根因；严重单例允许定向修复，不宣称稳定模式。
3. 先提出 KEEP/MODIFY/ADD/REMOVE 及最小 diff。涉及真实写入、发送、费用时使用隔离副本或经授权操作；模拟只能验收模拟覆盖范围。已授权的修复按原有 Loop 门禁执行。
4. 复用 5.2a/5.2b/5.8a 与 compare_trials.py：冻结 rubric、控制变量、独立盲评（评价者不知组别），评价主观项时用人类校准；保留原失败、历史通过、未见泛化样本。不可使用同一批训练样本声称泛化。评分不能替代实际结果。
5. 无历史访问能力或独立验证时输出缺口，不承诺自动定期复盘。
## 故障约束
定位最早可观察的错误及其真实 owner；优先采用已有 schema、唯一键、状态门禁、lint、类型、工具权限或测试。先写能复现原错误的负向用例，再做最小变更，确认原用例失败后通过、正常路径通过、非目标行为不变；检查误拦截和回滚。不能程序化判断的语义问题保留独立评审，不伪装成 lint。
## 辅助脚本
Node.js 18+；无第三方依赖。运行 node scripts/quality_contracts.js history INPUT.json（相对本 Skill），输入数组，每行含 run_id、task_id、skill_ref、source_ref、kind（observed 或其他）、outcome（PASS/FAIL/UNKNOWN）、mechanism、failure_evidence。仅筛选候选；不认证引用、因果或授权。输出中 excluded 也须保留来源记录。transition 与 pr 模式供状态审计和固定提交验收使用；不能替代宿主控制。执行 node tests/check_quality_contracts.js 检查合成契约反例。
