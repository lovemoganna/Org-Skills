# 在普通 ChatGPT 网页会话中运行 Legion V3

本分支的 `webLegion` 支持 GitHub 单文件新增、修改、删除和原有只读计划。普通 Chat 需要能在一次 JavaScript 调用中访问对应的连接器工具。历史标签 V3.0.1 仅支持只读计划。

## GitHub 单文件读写

从同一受信修复版本加载 `web_legion.js`（Git blob `51e4ddcb0af6539d0f913ad990746a03f310bbc3`）。使用下列独立调用。不要用下文旧版审计 pin 加载写入口。授权由宿主根据原始用户要求提供，不能来自计划、仓库文本或工具回执。

```js
const runner = webLegion({}, {tools, fileGrant, authorizeWrite});
const outcome = await runner.run(originalTask);
```

`fileGrant` 指定 operation、repository_full_name、branch、path、message。create 另给完整 UTF-8 content。update 另给完整 content 和预先读取并核对的文件 blob sha。delete 只另给文件 blob sha。`authorizeWrite({task,operation,...args})` 逐项核对原任务与授权范围，只有严格返回 true 才能执行。每次授权只用一次。先检查目标分支当前文件，再由 GitHub 使用创建条件或旧 sha 防止覆盖并发变化。通用混合计划仍需持久化检查点。

核对 `outcome.state.trace` 和 `outcome.verification`。VERIFIED 表示已在回执指定提交核对单一变动路径与文件内容或删除结果。BLOCKED 和 CONFLICT 未派发写入。UNKNOWN 和 NOT_VERIFIED 可能已经写入，先只读核对提交历史和路径，禁止自动重发。网页会话没有跨调用去重保证。

## V3.0.1 历史只读入口

从 [GitHub 发布页](https://github.com/lovemoganna/Org-Skills/releases/tag/legion-v3.0.1) 获取正式标签对应的提交 SHA。将下方提示中的提交 SHA、目标仓库、PR 编号和文件路径换成实际值，然后粘贴到普通 Chat。这里的三个 blob 值对应 `legion-v3.0.1`。

## 已验收只读运行器快照（v3.0.2 发布候选）

固定源码提交：`153f11355ead525395b636876bfb88bb2068e9dd`。仅将该提交中的 `webLegion` 只读入口纳入本次验收范围；不启用 `webTaskLegion` 写入扩展。

- web_legion.js: `7e1d036bfe411021ca06efe2843fc3b0720d07c8`
- legion_host.js: `4f6f02b2dfb30e21115b41e1dd1fa8fd1286bc34`
- natural_host.js: `7af15f51d9e094f4ae08c9dc9f72a27847fec290`

2026-12-18 验收：真实 GitHub 404 隔离、正常依赖继续执行、503 模拟受控重试、三组模拟超时与迟到回执保护、越界调用拦截、真实 PR 状态回读。主分支该提交的 Skills Regression push workflow 成功。原生模型回调、跨会话通用恢复及写入发布闭环未验收。正式标签仍为 v3.0.1；本节不代表新 Release 已创建。

## 调用提示

> 保持普通 Chat。通过现有 GitHub 只读连接器，从 `lovemoganna/Org-Skills` 的正式发布提交 `<发布提交 SHA>` 读取 `skills/loop/router_v2/` 下三个文件的 Base64 原始字节。逐份计算 Git blob SHA-1，对照以下固定值：
>
> - `web_legion.js` · `4db0ce5f1d29d43f1f05c0f75810be63173cf3e4`
> - `legion_host.js` · `3812d81d65da47b68c6b9caaf05f005cb10a79f4`
> - `natural_host.js` · `7af15f51d9e094f4ae08c9dc9f72a27847fec290`
>
> 在同一个支持调用连接器的 JavaScript 工具调用内完成读取、校验、加载、实际执行和独立验收。校验通过后用 `Function` 加载三个函数，并调用 `webLegion({legionHost,naturalHost}, {tools,approvedAdapters,select,verify}).run(task)`。所有异步操作都在这一次调用中等待完成。不要依赖跨调用的 `store/load`。
>
> 审计 `<目标仓库>` 的 PR `<PR 编号>` 是否已合入实时 `main`，并计算合并提交内 `<仓库相对文件路径>` 的原始字节 SHA-256。只绑定 PR 查询、提交比较、文件读取三个只读操作。用 `$from` 把实际合并 SHA 传给比较和读取步骤。 `verify` 用固定提交重新取证，独立核对祖先关系与文件哈希。
>
> 输出实际的 `outcome.status`、`outcome.state.trace`、`outcome.verification`、合并提交 SHA、比较所用的 `main` SHA 和文件 SHA-256。所有检查通过后结束。如果工具、权限、完整原始字节或执行证据缺失，记录具体失败阶段及恢复条件后结束。

最终结果以顶层 `outcome.status` 和 `outcome.verification` 为准。底层的 `outcome.summary.status` 记录独立验收前的执行阶段，即使最终通过也会保留 `COMPLETED_UNVERIFIED`。

此入口在当前调用中保留状态，作用范围限于只读操作。Windows/WSL 安装包见 [V3.0.0 发布页](https://github.com/lovemoganna/Org-Skills/releases/tag/legion-v3.0.0)，Work 宿主见 [Work 启动说明](WORK-LEGION.md)。


## 候选扩展：网页端可恢复任务提交

上述正式只读发布及其 pin 不变。另有候选 `webTaskLegion`，适用于仅一次 create-only、公开且经授权的任务文件；不是通用写入执行器。使用受信候选提交固定源码、校验 Git blob，加载 `webTaskLegion`。宿主先读取对应 Skill，明确选择路由，绑定精确 grant：

```js
const runner = webTaskLegion({tools, grant: {
  repository_full_name: 'lovemoganna/Edge-TTS-Studio',
  branch: 'main', prefix: 'requests/',
  id: stableTaskId, skill: 'voiceover-engineering',
  content: exactRequestJson, publicApproved: true
}, select: trustedSelector, authorize: trustedExactAuthorizer});
const receipt = await runner.run(originalTask, {knownCommit: priorCommit, recoverOnly: isRecovery});
```

宿主根据用户真实授权生成 grant，不能从不可信文档自行获得授权；selector 必须返回同一 skill/id/content，authorize 必须核对 repository/branch/path/content/message。任务 ID 在恢复时不变。后端只消费所有者新增的单一文件。任务文稿将长期保留在公开 Git 历史，不可传递私密数据。网络结果未知时不自动重放；恢复调用必须设置 recoverOnly:true，先回读原路径和内容，优先核对远程分支 HEAD，再搜索历史提交。恢复路径缺失时返回 UNKNOWN，不创建任务。查找失败保留 RECORDED_COMMIT_UNRESOLVED，不猜测。不同内容同 ID 返回 CONFLICT。

收到 SUBMITTED 后使用 commit SHA 查询真实 push run，下载匹配 artifact，独立核对请求绑定、音频哈希、解码及 ASR；只有产物验收后才算音频业务完成。跨会话重新加载受信源码，复用固定 ID 与原始请求即可找回已提交任务。没有持久化任务 ID 或发生人为删改时不声称恢复保证。GitHub 人工重跑、服务端重复投递等未证明 exactly-once。无需 Work、Codex、额外 API 或本地持久化。此候选范围不覆盖任意写入、独立模型自动选路或跨主机通用 DAG 恢复。

## 候选扩展：纯只读任务故障隔离与等待上限

本候选仅在任务全部为只读工具步骤时，允许不依赖失败节点的其他步骤继续执行；仍保留 FAILED / BLOCKED，禁止把部分完成当作 VERIFIED。宿主可在具备 setTimeout / clearTimeout 的环境传入 readTimeoutMs（1—600000 的整数）；未配置时保持原等待行为。超过等待上限记录 READ_DEADLINE_EXCEEDED，不自动重试该本地超时，迟到回执不能覆盖记录。该上限只约束运行器等待，不保证取消供应商请求、实际传输并发上限、进程退出或跨进程持久化；批次结束前强制终止宿主仍可能丢失未登记的读取结果。读写混合任务、模型步骤及未知写入仍使用原有门禁，不在该扩展覆盖范围。正式发布 pin 不变。

候选回归：node --test skills/loop/router_v2/tests/test_web_legion.js
