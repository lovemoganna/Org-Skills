# Motion template library — candidate (2026-12-08)

## Purpose
Select a visual structure according to the information being explained, not according to a fixed five-scene storyboard. Preserve the existing Remotion starter and its schemas. The new offline preview renderer is optional and cannot silently replace a production resolution, motion requirement or audio requirement.

## Actual implementation
`scripts/render_motion_preview.py` uses Python 3, Pillow and FFmpeg/ffprobe with a caller-supplied local font. Output is native 960×540, 12/24/30 fps; only 12 fps was exercised in this round. No online assets. Three palettes are defined (monokai, editorial, midnight); monokai and editorial were rendered. The existing Remotion starter remains available for full-resolution production.

| kind | Semantic purpose | Required scene items |
| --- | --- | --- |
| type | one central statement, contrast, conclusion | 2–3 short phrases |
| branch | decision and branching routes | root + two alternatives |
| hub | relationships and cooperation | 3–5 nodes |
| cycle | feedback or iteration | 3–5 stages; conceptual loop |
| verdict | ordered evidence and conclusions | 2–4 statements |
| timeline | chronological milestones | 2–5 labels |
| bars | comparable quantities, zero baseline | 2–6 labels, values, unit, source |

Each scene declares kind, title, caption, items, frames and beats (reveal seconds relative to the scene). Select by meaning; repeated use is justified when information has the same structure. Do not use animation merely for variety. Preserve text legibility, visual hierarchy and semantic consistency. Add a new component only when current structures cannot explain the content. Keep theme independent of scene type; visual brand consistency is not the same as repeating a layout.

## Voice and timing
For this repository owner's Chinese narration, prefer zh-CN-YunxiNeural when no explicit voice is supplied. Explicit user parameters take precedence; do not fix speed globally. Generate or reuse verified matching audio first. Source text hash, voice and parameters must match. Derive scene boundaries from measured narration; use authored beats or measured cue timestamps; never call silence/estimated cues word-level ASR. Preserve existing audio on visual-only revision. If speech/ASR or actual listening is unavailable, state it. Do not synthesize again merely to change visuals.

## Run
From the skill directory:
```sh
python scripts/render_motion_preview.py assets/motion-preview-fixture.json preview.mp4 --font /path/to/chinese-font.ttc
```
Optional --audio PATH requires narration duration to match the integer frame timeline within one frame. Output must not already exist. The script fully decodes the rendered video; independently check frame count, sound, start/middle/end and actual pixels. This is a preview contract, not a new version of the production VideoSpec.

## Reference research (public GitHub README, inspected 2026-12-08)
- https://github.com/reactvideoeditor/remotion-templates — README describes 81 reusable frame-driven React templates; inspiration for a component catalog, not a copied dependency.
- https://github.com/calcuforge/remotion-video-template — README describes 14 YAML-configurable components, theme, captions, audio timeline. Borrow the configuration/data separation, not proportional timing as a substitute for speech alignment.
- https://github.com/loerstudio/remotion-motion-graphics — README describes nine MIT components, shared theme and semantic graphics, word-level captions; its selection product is not assumed open.
- https://github.com/motion-canvas/motion-canvas — MIT 2D motion graphics and animation runtime; defer engine integration until needed.
- https://github.com/ManimCommunity/manim — MIT math animation; defer integration until mathematical transformation is requested.
- https://github.com/imjszhang/awesome-code-video — discovery index, not a blanket license to copy listed assets or footage.
- https://github.com/remotion-dev/remotion — existing engine; review its separate license before commercial use.

No third-party source or media copied. Future candidates: line/area graph, counter, stacked bar, split comparison, code highlight, UI walkthrough, kinetic captions, image parallax, masks/transition, camera and equation transform. These are a backlog, not implemented features. Evaluate one representative scene and failure path before adding each family; prefer the current engine, add dependencies only for measured gaps.

## Evidence and limits
Local real renders: existing 57.624s Yunxi narration reused, five scene kinds, 691 frames, 960×540, 12fps with AAC; independent silent editorial fixture with timeline and bars, 8 seconds, 96 frames. Both fully decoded. Four negative cases rejected: unknown scene, absent chart source, beat outside window, negative chart value. Actual frame differences observed for all seven scene kinds. Actual frame review revealed hub line through label; moved line start to circle boundary, rendered original again. Final voiced file SHA-256 af4dcc5dc34735f0e939a41251ec1c613d7504957b4a0b785a83cd2702457409; fixture SHA-256 24b7ec4a9eeb02da9708004432634698d156b0f1e4cec17a571f1d0f8a9a3bec.
This does not establish word-level timing, full ASR, human listening, all item counts/themes, production HD, or independent cross-topic aesthetic judgment. Original 1080p video remains the accepted baseline; preview is a candidate, not its replacement. User's feedback on original film is positive, new preview not yet user-reviewed. Do not merge based only on these local checks.


## V3–V4 extension — 2026-12-08 (candidate)

The earlier 540p-only statement refers to the V2 evidence. The same renderer now accepts `scale: 1|2`; scale 2 directly draws 1920×1080. Additional scene kinds: `code` (line focus), `parallax` (three original graphic layers), and `image` (local image camera). Total: ten scene kinds. The existing nine were compared against the previous renderer at first/middle/last frames on representative fixtures: 27 pixel-identical frames. Not a proof of all input combinations.

### Local image camera
Use only a permitted, real local asset. `asset` is a relative path resolved beneath the spec directory, `source` is a short visible provenance string, and `camera` contains two objects with `zoom` (1–1.6) and `focus` (normalized [x,y] each 0–1). The image viewport uses a cover crop (832:275); at zoom 1, non-matching aspect ratios may already crop, so check full-context compositions and never label a cropped view as the whole original. A camera position is clamped to the source bounds. Titles and captions stay in fixed screen coordinates. No automatic online retrieval, no remote URL and no path traversal. Provide source image with the project. Choose motion to reveal a meaningful detail, not continuous zoom for decoration.

### Caption review recovery
When an existing voiced clip and actual ASR timestamps exist, preserve the original audio. `scripts/render_review_captions.py BASE_MP4 ORIGINAL_AUDIO REFERENCE_TXT REVIEW_JSON OUTPUT_MP4` requires an explicit review-only manifest with `status: review_only`, `timestamp_kind: asr_estimated_word`, `video_sha256`, `audio_sha256`, `reference_sha256` and nonoverlapping `cues` ({start,end,text}, seconds). All cue text must reconstruct the reference excluding line breaks. Bind the manifest to the actual media; hashes establish byte identity, not spoken meaning or independent correctness of the reference mapping. The input must reserve the bottom safe area; check actual frames and font availability (Noto Sans CJK SC). No ASS injection, no overwrite. This script burns clause-level reference captions, re-encodes only video, verifies encoded audio data and frame count unchanged, and fully decodes output. It deliberately does NOT award verified status, run ASR or perform forced alignment. Preserve the ASR CER and human review requirement. Never use this script to bypass failed semantic or timing acceptance.

References read in this iteration: [Motion Canvas camera](https://github.com/motion-canvas/motion-canvas/blob/main/packages/docs/docs/getting-started/camera.mdx) (independent camera/viewport), [RVE templates](https://github.com/reactvideoeditor/remotion-templates) (Ken Burns image motion), [Remotion animated captions](https://github.com/remotion-dev/animated-captions) (timestamp-driven caption presentation). Mechanisms independently implemented; no third-party source/media copied.

### Evidence
- Original public Legion narration from Edge-TTS-Studio run 48093460081, timestamp artifact 16185480355 from run 48098240450: independent faster-whisper/base CER 5.263%, above 5% gate. 216 timed units; 18 reference-text cues; retained as review-only. No resynthesis.
- Full HD review video: 1920×1080, 24fps, 1383 frames, 57.625 seconds, full decode, original encoded audio retained. Output SHA-256 72958bb23e667fb5abaeaaf5cc246a1868aca468874738659876f3c90c80f85c. Local representative frame reviewed; no human listening or exact word-level timing verified.
- Local new image-camera clip: six seconds, native 1080p/24fps, 144 decoded frames. Original synthetic network illustration, not operational chain data. Corrected source composition to fit wide viewport. Test suite: five tests passed locally, including real HD render and actual caption mux with audio retention. Eighteen camera geometry checks, invalid cue/path inputs and symlink escape rejection. Tests use synthetic data and no private assets.
- Dedicated remote CI remains a separate gate; check actual workflow conclusion before merging. No production or release approval inferred.
