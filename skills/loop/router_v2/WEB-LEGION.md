# 在普通 ChatGPT 网页会话中运行 Legion V3

普通 Chat 可通过 GitHub 连接器加载 Legion V3 的只读入口。当前支持核验 PR 合并提交是否在实时 `main` 历史里，并为该提交中的指定文件计算原始字节 SHA-256。会话需要现有 GitHub 只读连接能力，以及可在同一个 JavaScript 工具调用里访问连接器的运行环境。

从 [GitHub 发布页](https://github.com/lovemoganna/Org-Skills/releases/tag/legion-v3.0.1) 获取正式标签对应的提交 SHA。将下方提示中的提交 SHA、目标仓库、PR 编号和文件路径换成实际值，然后粘贴到普通 Chat。这里的三个 blob 值对应 `legion-v3.0.1`。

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
