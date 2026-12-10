# Visual direction — R3 candidate (2026-12-10)

## Purpose
Choose visual grammar according to what the viewer needs to understand, not a random palette or a fixed sequence of templates. The delivery contract stays unchanged; this reference does not supersede the V5 gate, existing renderer, or review-only speech status.

| Grammar | Use when | Composition / motion | Failure example |
|---|---|---|---|
| Editorial | argument, comparison, evidence judgment | asymmetrical typography, whitespace, sequential emphasis, strike/reveal | generic dashboard, decorative bars that imply measured data |
| Topology | relationship, routing, causality, system structure | spatial nodes, explicit edges and branch semantics, meaningful signal flow | arrow incorrectly implying causality or equivalence |
| Geometric motion | abstract mechanism, transformation, aggregation | continuous geometric state change, spatial metaphor, sparse explanatory labels | attractive but ambiguous motion that omits a necessary mechanism |
| Documentary | actual events or source footage | evidence-led shot selection, continuity, context-preserving crop | invented footage or motion substituted for evidence |

Documentary is a direction option only; not implemented or tested in R3. Do not confuse grammar with renderer capability. A project can mix grammars if transitions are intentional. Repetition can be useful for comparison. Do not mandate three alternatives for routine jobs. For an unresolved aesthetic decision, use the same excerpt, script/audio, frame profile and semantic requirements to compare at least two materially different approaches; record why the selected one explains the topic. Avoid tool branding and invented statistics.

## Direction contract (before render)
For each important beat, record: original statement, intended viewer understanding, visual representation, movement purpose, timing evidence, what must not be implied. Use the existing spec and direction sidecar; do not introduce a competing production schema. When using visual metaphor, identify the real concept and preserve all indispensable causal steps. Unmeasured bars/nodes must not be mistaken for actual counts. Verify arrow direction, distinction vs causal link, source provenance, and completeness of transitions. Do not equate a changing pixel with meaningful animation.

## Actual controlled study — public Legion narration
The existing 57.624s Yunxi MP3 from Edge-TTS-Studio run 48093460081, artifact 16183900049 (SHA256 adf59825cb47e38178a23f6a60cf4af727ef499da46f0af70d47466cdd962c22) was cut to first 21.000s as 48kHz mono PCM WAV (SHA256 a3b76c690ed62a721076bd7fb5bbd65824e26b6023cf228aa6b7af450aee841d). Approximate beat boundaries 5.3s and 10.56s from existing ASR review artifact 16185480355; CER 5.263%, no new ASR or human listening, not forced alignment. Excerpt covers first two paragraphs (collaboration, outcome not output, target/constraints, necessary tools, complexity-based routing). Same original audio segment for each version; no resynthesis. Native 1280x720, 24fps, 504 frames, 21.000s video/audio each, Python 3.13.5, Pillow 12.3.0, FFmpeg 7.1.5. The local standalone fixed-script study is not an extension of production renderer, not a reusable general scene engine; no media or study renderer is committed in this round. Source SHA256 8c970925f1cb951b2d3d9e15782ba00f56725fb4aefb14b254271e8f47ccbf74, Git blob 2e3f79bbabfab92c9c8fe99f84350d6eb6f39a20; delivered separately in conversation with source archive, actual clips and verification. Source requires local CJK fonts, Pillow and FFmpeg; inputs can be recreated from the original audio using ffmpeg -i original.mp3 -t 21.0 -ar 48000 -ac 1 -c:a pcm_s16le excerpt.wav. Archive does not include original audio or fonts.

| Beat | Editorial | Topology | Geometry |
|---|---|---|---|
| 0–5.3s collaboration | typographic hierarchy + named skill strips | spokes toward a task hub | moving forms converge around task |
| 5.3–10.56s output vs outcome | strike-through and reveal | explicit inequality and completion symbol | particles converge into completion symbol |
| 10.56–21s routing | staged text with branching | nodes and edges reveal | path and branch deformation |

Two real render passes, three clips each, complete decode succeeded. Initial decoded frames at 3.5/9.5/19.5s identified: abstract bars suggested quantitative data; topology arrow implied more output produces completion; geometric branch omitted necessary skill selection. Replaced bars with labeled nonquantitative strips; changed arrow to inequality; included skill/tool selection in geometry. Re-rendered all three into separate revision; final nine sampled frames inspected. All six outputs completed full FFmpeg decode. Final 3 share identical decoded audio SHA256 aee9d3eeafaa119cb171c98f06c12141359bd394c41085c803d5481e7d59a642. Final MP4 SHA256:
- editorial 8f1e77d23680a05f1d37cefdec85c533475721b37070813bf8134189e1821178
- topology 758998839ebe516a6a499275078432f6db79a0af8152baa2ec703955429db072
- geometry 81d6bc5bd8c66f73d9bf2da146eb23b3ea0589a7d66407b47e64a4005606b569

Result: distinct composition and motion, not just color variants. Topology is the preferred candidate for this particular mechanism because it retains explicit task and routing relations; editorial is suitable for evidence/argument; geometry is more abstract and has weaker standalone explanatory detail. This is author review of sampled frames, not independent audience preference, full continuous visual review or human listening. Motion is still simple, no 3D or cinematic claim. No new production 1080p/57s render, no cross-topic validation. R3 evidence supports direction differentiation only; aesthetics and ASR remain release blockers. Do not merge.

## R9 continuous world study
For motion-led promos or recurring slide-like feedback, use [motion direction and structural review](motion-direction-r9.md). Preserve semantic direction rules and the V5 gate; the new gate is a distinct scoped review, not a replacement or proof of artistic quality.
