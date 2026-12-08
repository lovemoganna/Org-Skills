---
name: voiceover-engineering
description: 在网页端或具备授权 GitHub 连接器的宿主中，将公开普通话文稿合成为真实可试听、下载的 MP3/WAV，支持音色对照、响度匹配、ASR 初筛和产物校验。仅音频任务使用本 Skill；完整视频使用 video-production-loop，已有语音转录不走本 Skill。
---

# Voiceover Engineering

复用 [Edge-TTS-Studio](https://github.com/lovemoganna/Edge-TTS-Studio)，不复制合成引擎。已验证后端基线：3df6e8c342bc00fbe6a0e47b7c4705e7077604da。执行前读取实际 main、SKILL.md 和工作流，确认契约未改变；若改变，先验证兼容性，不默默沿用旧参数。

## 执行边界

- 只接受明确可公开的文稿；GitHub Issue、日志及 Artifact 可能公开。私人、公司内部、未知公开权限文稿不提交，改用受控环境或报告阻塞。
- 用户指定音色优先；对比女声使用 all-female；未指定时晓晓仅为技术初筛候选。新网页任务支持 voice、rate、pitch、volume，默认 -5%、+0Hz、+0%。
- 普通 ChatGPT 网页优先使用同一可信版本 web_legion.js 的 webTaskLegion 入口。宿主必须核对用户授权公开、固定任务 ID、仓库、分支、目录和完整请求内容；文件一经创建不覆盖。旧 webLegion 仍保持只读，通用多步骤写入门禁不变。
- 没有 GitHub 写权限、实际任务入口或语音文件取得能力，明确阻塞。严禁 eSpeak 等低质降级。

## 最短执行路径

1. 固定原文、音色、输入范围和验收口径。核实后端 HEAD 及当前身份。只有已授权公开任务才提交。
2. 按 [网页调用协议](../loop/router_v2/WEB-LEGION.md) 构造 schema=1 的任务 JSON（id、text、voice、rate、pitch、volume），通过 webTaskLegion.run 提交 requests/<稳定ID>.json。仅在用户明确允许文稿长期公开于 Git 历史时执行。固定 ID 用于恢复；恢复必须设置 recoverOnly:true，先核对分支 HEAD 再搜索历史提交，路径缺失时不创建；禁止另起 ID 逃避冲突。SUBMITTED 仅表示任务文件和提交已回读，不是音频完成。
3. 用任务 commit SHA 查询 push 事件的 Edge TTS Web Request 工作流；唯一匹配后读取作业和 edge-tts-web-audio artifact。核对 request.json 中任务 ID、commit、请求 SHA-256、文稿 SHA-256 与参数。若找不到提交或运行，报告 UNKNOWN/未完成；不得盲重发。
4. 获取 job 和 artifact，下载真实 ZIP。验证路径安全、ZIP CRC、报告 text_sha256、选择音色、原始 MP3 与匹配 WAV 的 SHA-256、完整解码及报告状态。核对 asr.json 的 raw_cer、归一化 CER 和实际转录。
5. CER ≤ 5% 为初筛通过，非零错误须人工复核；忽略标点、空白及简繁体差异，不忽略词义差异。人类自然度、发音、节奏和情绪必须实际试听，无法听审则注明。
6. 返回实际音频或精确 artifact 链接，不只给代码。未完成任务给已观察状态、run URL、阻塞及恢复条件；不得承诺后台继续。保存已取得产物，不重做已通过步骤。

## 与其他 Skill 的职责

- video-production-loop 需要旁白时按授权选择此后端；本 Skill 仅负责音频，不接管视频编排和渲染。
- loop-engineering-meta 仅在可复现故障时用于根因与最小回归；skill-quality-eval 用于独立评估（若实际存在于当前宿主）。本文件存在不证明运行器已接管。
- 证据：后端 run 47975170952 成功通过六项单元测试及两种女声的真实合成、响度匹配、ASR 初筛；Issue 1/run 47973412986 验证自动触发和合成但 ASR 当时失败。新的泛化验证与 Router 原生端到端评测分别记录，不混淆。
