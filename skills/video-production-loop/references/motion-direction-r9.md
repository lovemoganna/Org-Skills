# R9 Motion direction and structural review (candidate)

Research: Bang Motion fixed commit https://github.com/bangtutorial/bang-motion/tree/c1aa65e921c970d858705fcb4a53a8294d1a4131 (MIT). Borrow principles, not source code or gallery assets. Relevant references: anti-ppt.md, opener-konsep.md, techniques.md and architecture.md. GSAP timeline documentation https://gsap.com/docs/v3/GSAP/Timeline/pause/ and https://gsap.com/docs/v3/GSAP/Timeline/seek/ ; video presentation callback reference https://developer.mozilla.org/en-US/docs/Web/API/HTMLVideoElement/requestVideoFrameCallback . The latter is a research lead only: no new footage adapter implementation.

## Choose concept before drawing

For a new creative or repetitive promo, compare concept hypotheses (e.g. continuous world, product use, object metaphor, kinetic typography, problem/solution, evidence montage). Select by what viewers should actually understand, what assets and host support exist, and whether the story benefits from camera/subject continuity. Do not require three alternatives on every routine job or erase an approved series identity. For Edge TTS Studio this study chose continuous manuscript-to-signal-to-file because the product's real public audio waveform and audition artifact express the causal sequence. Considered alternatives: simulated UI journey (rejected because the tool is not a standalone live site), repeat of abstract wireframe sphere (rejected because it adds little new product meaning). These are reasoning alternatives, not three rendered prototypes.

Keep palette, typography and motion signature sourced from theme/brand; label derived colors, do not invent official brand. For a repeated look, compare action, shot, transition, opening and ending structure against prior artifact. A changed color is not a changed sequence. Do not impose compulsory zoom, grain, bright motion, two-layer backgrounds, or persistent objects on documentaries, evidence, tables or approved minimalism. A real still or cut can be correct. Text or labels are not inherently PPT; irrelevant repeated page swaps, decorative motion in place of an action, tiny unreadable subjects and repetitive transitions are review signals.

## Executable plan review

```sh
python scripts/direction_gate.py promise.json direction.json --prior prior-direction.json
```

Both inputs version 1. Independent promise locks kind, mode, total frames and optional min_substantive_share (positive when motion_led; threshold a project-specific assumption, not measured aesthetics). Direction declares concept, opening/ending, style palette/type/motion rationale, frame-contiguous beats with typed action/shot/transition plus subject, intent and movement_reason. See the actual candidate study JSON for example. Gate computes duration-weighted planned substantive action share, not moving-pixel or quality percentage. Mismatch/invalid coverage/underpromise blocks; similar fingerprints or repeated fade patterns warn. Exact arrays and strings are a narrow heuristic; renamed labels or adversarially declared actions can bypass similarity/motion judgment; never treat output as proof of rendered motion. Retain original promise independently; direction_report input hashes bind review to chosen plan. Existing offline V5 gate remains unchanged. Neither plan gate is universal or an authorization token. Review actual MP4, semantic continuity, captions and audio separately.

## Browser adaptation

Use R8 unchanged. Candidate study adapter expects local scene.html, input.json, environment.json, trusted plan, Python Playwright, /usr/bin/chromium, FFmpeg and declared fonts. Page must configure assets and expose window.OPENER.W/H/DURATION/ready/async seekFrame(seconds) and canvas. It verifies browser version and actual font bytes, exact profile, reverse-seek JPEG consistency per segment, errors and canvas output. No network and no native video clips; direct Canvas capture only. Browser dependency lock is incomplete (Playwright version not enforced). GSAP/HyperFrames/Remotion are not certified by this adapter; native HTML interface compatibility does not equal a runtime test. Browser preview is not yet a packaged interactive scrub player. Preserve source/asset dependencies; use explicit error on seek timeout and verify actual video frame when future footage support is added.

See studies/continuous-product-r9 and render-engine-study.md for actual evidence.
