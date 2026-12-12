# 语义分镜与运动契约（新增，可独立于渲染器执行）

适用于新建知识解说、机制演示、产品介绍和需要重做视觉叙事的任务；单纯换 BGM、转码、修字幕不触发。保留原 VideoSpec 和五种旧场景的兼容性。新增契约是制作门槛，不是新的渲染引擎。

## 先理解再选画面

锁定一条核心观点；每个语义节拍记录唯一 ID、信息、证据与真实时间窗。证据可为来源链接、原始素材或明确标记的概念示意。优先按关系选视觉：流程→状态变化与箭头；因果→前因后果；数量→真实数据图；空间→地图/空间运动；对比→同尺度对照；代码→真实操作和输出。不要用无意义动态卡片替代机制。字幕是辅助而非画面正文的复制品。

口播优先使用已获认可的音色，实际生成音频后取得句/词时间戳，记录配音和对齐文件；不能取得可靠对齐则停在计划或明确降级，不捏造时间戳。无口播以阅读时间和动作作为节拍。先用粗分镜估时，再以实际音频锁定帧窗；时间戳采用统一绝对帧、左闭右开区间。跨镜的长语义先拆分节拍。

## 分镜与运镜

每镜记录目的、视觉表达、渲染器、实现配方、主体、起止景别、单一主运动、速度及语义 cue（动作与触发帧）。静镜也是有意选择；避免为了反 PPT 强行晃动。复杂组合镜头拆成段或采用专用配方并单独验证；不把 2D 缩放冒充光学变焦、3D 视差或真实 dolly zoom。锁定字幕安全区，运动结束后给必要阅读时间。新配方先实现代表性镜头；实际渲染器没有该能力就更换经验证的实现或明确降级，不允许只写 camera 字段宣称已实现。

## 使用与验收

参见 ../assets/shot-plan-example.json（合成测试数据，不存在真实音频或对齐文件）。将真实计划写入工程 shot-plan.json：
```sh
node scripts/check-shot-plan.mjs /path/to/shot-plan.json /path/to/VideoSpec.json
node --test tests/shot-plan.test.mjs
```
第二个参数可省略（自定义渲染器）。校验脚本退出非零则修计划；通过后按 previewFrames 输出预览并实际目检。对比实际音频、字幕、画面事件；对齐文件真实性、引用有效性、镜头实现、视觉质量、音频主观质量均需单独检查。只修失败镜头或依赖它的剪辑；最终全片仍需完整解码。未检查的维度标 not_checked。实际时间戳或语义变化后重生成计划、预览和成片验收证据。

## 参考来源与取舍（2026-12-12）

- https://github.com/Vincentwei1021/video-talkcraft/blob/main/SKILL.md ：语义驱动镜头、对齐时间轴；不复制其大型运行时或未经实测的卡片。
- https://github.com/ThreeFish-AI/vibe-video/blob/main/SKILL.md ：证据取证、句级时间源与草渲检查；不强制新增平台依赖。
- https://github.com/heygen-com/hyperframes/blob/main/skills/hyperframes-cli/SKILL.md ：快照和结构检查；不替换现有 Remotion。
- https://github.com/kellykampen/agent-skills/blob/main/skills/workflow/remotion-explainer-video/SKILL.md ：按结构选图，先看关键帧。
- https://github.com/sb-dev/video-production-skills ：按失效环节定向返工。
