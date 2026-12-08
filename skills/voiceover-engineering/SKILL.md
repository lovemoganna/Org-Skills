---
name: voiceover-engineering
description: 在网页端或具备授权 GitHub 连接器的宿主中，将公开普通话文稿合成为真实可试听、下载的 MP3/WAV，支持音色对照、响度匹配、ASR 初筛和产物校验。仅音频任务使用本 Skill；完整视频使用 video-production-loop，已有语音转录不走本 Skill。
---

# Voiceover Engineering

复用 [Edge-TTS-Studio](https://github.com/lovemoganna/Edge-TTS-Studio)，不复制合成引擎。已验证后端基线：3da3c453331b8e826617ccbdc1c6fa3002ec05c3。执行前读取实际 main、SKILL.md 和工作流，确认契约未改变；若改变，先验证兼容性，不默默沿用旧参数。

## 执行边界

- 只接受明确可公开的文稿；GitHub Issue、日志及 Artifact 可能公开。私人、公司内部、未知公开权限文稿不提交，改用受控环境或报告阻塞。
- 用户指定音色优先；对比女声使用 all-female；未指定时晓晓是暂定技术初筛候选，并非用户已认可的音色。Issue 入口固定 -5% 语速、+0Hz 音调、+0% 音量；定制参数使用 GitHub 手动工作流，不能声称 Issue 支持这些参数。
- 当前 ChatGPT 网页的 web_legion.js 仅派发白名单只读工具，catalog 为空，不能派发 Skill 或创建 Issue。当前可用路径是经用户明确授权后由可信宿主直接调用 GitHub 工具；不是军团原生接管。Work/portable 宿主须实际发现本 Skill，并独立验证路由。不得扩大只读白名单、绕开持久化或 sink 原子写入门禁；GitHub Issue 创建未证实具备原子防重能力，不能标记 sinkAtomic=true。
- 没有 GitHub 写权限、实际任务入口或语音文件取得能力，明确阻塞。严禁 eSpeak 等低质降级。

## 最短执行路径

1. 固定原文、音色、输入范围和验收口径。核实后端 HEAD 及当前身份。只有已授权公开任务才提交。
2. 在提交前记录当前 issues 事件的运行集合，创建一次 Issue：标题 TTS: all-female 或 TTS: <ShortName>，正文仅为原文。记录 issue ID、编号、时间和后端 SHA。未知提交结果先按标题、正文、时间、身份对账，不盲重放。
3. 查询该 SHA 对应 issues 工作流。结合提交前后新增 run、实际事件证据及最终报告文稿哈希确定唯一对应关系；多个可能 run 时不猜测。并发任务可能取消排队 run；不宣称 exactly-once。
4. 获取 job 和 artifact，下载真实 ZIP。验证路径安全、ZIP CRC、报告 text_sha256、选择音色、原始 MP3 与匹配 WAV 的 SHA-256、完整解码及报告状态。核对 asr.json 的 raw_cer、归一化 CER 和实际转录。
5. CER ≤ 5% 为初筛通过，非零错误须人工复核；忽略标点、空白及简繁体差异，不忽略词义差异。人类自然度、发音、节奏和情绪必须实际试听，无法听审则注明。
6. 返回实际音频或精确 artifact 链接，不只给代码。未完成任务给已观察状态、run URL、阻塞及恢复条件；不得承诺后台继续。保存已取得产物，不重做已通过步骤。

## 与其他 Skill 的职责

- video-production-loop 需要旁白时按授权选择此后端；本 Skill 仅负责音频，不接管视频编排和渲染。
- loop-engineering-meta 仅在可复现故障时用于根因与最小回归；skill-quality-eval 用于独立评估（若实际存在于当前宿主）。本文件存在不证明运行器已接管。
- 证据：后端 run 47975170952 成功通过六项单元测试及两种女声的真实合成、响度匹配、ASR 初筛；Issue 1/run 47973412986 验证自动触发和合成但 ASR 当时失败。新的泛化验证与 Router 原生端到端评测分别记录，不混淆。
