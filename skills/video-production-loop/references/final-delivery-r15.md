# Strict final-delivery contract (R15 candidate)

For new plain MP4 final exports with fixed integer CFR timing and one full-length mixed audio track (or explicitly silent), use the existing verify_media.py with both --delivery-contract and --expected-contract-sha256. Legacy calls without these options are unchanged, including known limitations; do not treat a legacy pass as a strict contract pass. This is technical verification, not aesthetic, semantic, speech or listening approval.

Lock the required profile independently of the candidate media. Example contract:
```json
{"schema":1,"width":1920,"height":1080,"fps":24,"frames":240,"audio_mode":"narration"}
```
Audio modes: silent, narration, bgm-only. Record the trusted exact file SHA-256 when approving the contract, not from a failed candidate or a substituted spec. For independently established picture/audio packet hashes (e.g. a validated mother/master or mix), optional video_packet_sha256 and audio_packet_sha256 bind those encoded streams. A digest computed from the candidate itself does not establish independent provenance. The spec's dimensions, fps, and total frame count must match the independent contract. A contract is not an authorization token.

```sh
python scripts/verify_media.py --video final.mp4 --spec spec.json --out new-review-dir --audio required --delivery-contract contract.json --expected-contract-sha256 <trusted_sha256>
```
For silent use --audio forbidden. Strict mode requires a new output directory and does not accept optional audio policy. No new fields required for legacy mode.

Strictly checks one video stream, exactly one audio stream if audible and no extra streams (including embedded subtitles/data), MP4-family demuxer, declared dimensions/fps, decoded exact frame count, zero start, video stream duration and every best-effort presentation timestamp against the rational integer CFR grid (half time-base tick). For audio it checks zero start within one sample, stream duration and decoded coverage within one video frame, and actual decoded audio timestamp continuity within one audio/time-base tick; legacy signal checks, full decode and review frame extraction still run. Reports actual packet hashes and strict result. A full audio track may contain intentional silence; this does not establish word-level coverage, BGM-only semantic identity, audible speech everywhere, true peak, loudness target or quality. AAC padding or other codecs may fail at high fps; do not silently relax constraints. VFR, multiple language tracks, embedded subtitle tracks, intentional partial-length audio and variable/rational noninteger fps require a separate explicit contract and verifier, not this candidate. Run on immutable/cooperating local inputs; not a concurrent snapshot, security sandbox or independent provenance oracle. Inputs are scanned multiple times and may cost more on long footage.

Regression: python tests/test_delivery_contract.py (and python -O). Real synthetic FFmpeg media include a 48-frame two-second VFR counterexample with unchanged avg 24fps (modified two sample durations in fixture-only stts table, total unchanged), short and duplicate audio. All three are accepted by the legacy technical path; strict rejects. Historical R9, R11, R12 master and captioned exact-file hashes independently matched earlier recorded hashes and all four passed strict mode. See render-engine-study.md for hashes and scope. Source references: https://ffmpeg.org/ffprobe.html and https://ffmpeg.org/ffmpeg.html . No main merge.
