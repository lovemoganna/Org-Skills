# R12 actual orbital narrative

See ../../references/narrative-r12.md and ../../references/render-engine-study.md. This repo contains exact tested scripts and final plan; original R11 visual, original and revised voice clips, reports, stems, both final videos and checks are in the conversation evidence archive (not committed to Git). Copy the actual archive study files into this directory and verify independently recorded source/plan/report hashes before rendering.

```sh
python test_av_narrative.py
python -O test_av_narrative.py
python av_narrative.py plan-final.json new-mix --expected b248de16bee40642f16a8a05868eef42c2ceebb37591b2416aa676573666d429
python finalize_av.py plan-final.json mix-final new-final --expected-plan b248de16bee40642f16a8a05868eef42c2ceebb37591b2416aa676573666d429 --expected-mix-report 51b44ac8295677f3becc012ebfed10d7cd514e33b4510e94ea3598f74bf9cf4c
```

The second command for rendering uses the archived verified mix, not an arbitrary newly produced report. If re-mixing on another environment, independently verify new mix evidence before authorizing its digest. Requires Python, FFmpeg/ffprobe with libx264/ASS, Noto Sans CJK SC. Video and audio digests may differ across encoder versions; do not pass freshly computed digests as trusted without reviewing evidence. All output dirs new. Real visual uses NASA Johnson archive with attribution, not original sound or endorsement. The finalizer is fixed to 240 frames / 24 fps / 1920x1080. Review required; no human listening.
