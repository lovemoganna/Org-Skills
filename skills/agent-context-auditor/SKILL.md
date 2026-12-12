---
name: agent-context-auditor
description: 审计 Agent 工作区内的指令、Skills、工具配置、上下文和规则与代码漂移；用于能力退化、冗余、冲突及升级维护。默认只读，不承担任务执行或权限裁决。
---

# agent-context-auditor

## 执行
- 确认目标工作区、任务族、可读取范围和当前版本。按全局/项目/任务作用域盘点可见 AGENTS.md、CLAUDE.md、Skill 入口、依赖、MCP 权限和经授权的记忆摘要；不读取秘密文件或无关私人记录。无法访问项标 UNKNOWN。
- 建立清单：路径/版本/生效范围/owner/实际证据/依赖。识别重复、矛盾、过时、无关、缺失依赖。对代码约定与文档不一致，核对真实调用及测试；不得自动以代码覆盖安全政策。
- 每项输出 KEEP/MODIFY/REMOVE/UNKNOWN、原因、影响、最小 diff 及回滚。安全权限和验证减弱单列；删除或写入需要实际授权。
- 获准修改后回读 diff，按受影响任务回放；保护规则不得静默移除。独立评审实际表现，无法执行则标未验证。
## 验收
可见资产覆盖、冲突证据与优先级、未覆盖范围、修改前后结果及风险。没有缺陷则 KEEP，不为精简而删除。
来源：[工作区审计](https://copybook.page/t/audit-your-agent-workspace-before-blaming-the-model)、[规则漂移](https://copybook.page/t/review-outdated-claude-md-rules-against-your-code)。
