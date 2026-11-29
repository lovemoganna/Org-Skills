# Copybook 吸收决策与候选边界

基线 b5fe9ab6f2a1f56fa7569811fe2cfd6375e42b5a；PR #136 仍独立维护，不改其运行器。来源 https://copybook.page/tips 。

本批：历史回测、工程约束、固定 SHA 验收、六个独立领域 Skill、视频/市场按需扩展。原生军团生产宿主、真实历史样本 A/B、应用压力验收、外部 Skill 动态安全测试均未执行。设计参考仅作为后续真实 UI 任务的研究输入，不扩展文档 HTML Skill 职责。Coordinator 的 Herdr/CLI 依赖不引入，不宣称解决生产部署。原有 scope、权限、路由、STATE 和故障收敛规则不重复。源提示的绝对化建议（例如无条件禁止缓存、固定样本数、文档与代码冲突时总以代码为准）不吸收。

本轮在连接器 JS 执行环境运行纯函数合成用例 23 项通过；不代表 Node CLI、CI、真实 Agent 评估或独立验收。用例中的 PR #136 两个真实 SHA 只作为固定提交门禁反例，测试回执为合成样本。回滚：撤销本候选提交，不动生产分支和 PR #136。后续按各 Skill 的真实场景验收，未验收不晋升。

## 第二轮真实材料审查（2026-11-29）
- 授权读取招聘雷达质量记录和最新实际调度结果，三次不同周期的业务结果均未通过，归入宿主必要能力缺失的审查候选。调度 completed 不代表业务完成，部署 Skill 版本未知。原始私人运行数据不进入公开仓库。未进行真实历史 A/B，不宣称因果或生产修复。
- PR #136 当前 head ea7fc6c1f459aa6817b1ab54dba4b29575d3c4eb 的三个 CI 工作流成功，旧 head 回执被候选门禁拒绝；当前 CI 通过并不覆盖独立审查发现。读取 [P2 审查发现](https://github.com/lovemoganna/Org-Skills/pull/136#discussion_r4730412594)，以固定版本真实 writer 源码及隔离模拟 provider 重放 1000 行容量边界：一次 append 后 1001 行，dispatch/verify 均报 full-history coverage unavailable；未写真实表，未改 #136。本轮新增 Skill 的空轨迹误通过已修复，新增负向用例；不是原生持久化验收。
- 真实候选仓库树 38 个顶层 Skill，六项新增缺少 canonical 路径索引条目，已补齐；五个原有未列条目不属于本次改动。未审计用户本地配置、记忆或实际 MCP 授权。
- 外部 [Coordinator 固定版本](https://github.com/Heyvhuang/copybook-skills/tree/30bd1d89ceea36d941963d8dbd953d3050078505/standalone/coordinator)：只读检查入口及六个脚本；SKILL.md 明示 worker 全权限，batch.sh:23 可 push，gemini.mjs:22,29,32 将图片/提示发往外部模型网关。与禁止外部模型 API 和最小权限的约束冲突，原样安装 REJECT；其余文件/依赖与动态行为未全查，未运行外部脚本。只保留可复用调度机制。
