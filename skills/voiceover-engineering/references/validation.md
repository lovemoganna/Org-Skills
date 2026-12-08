# Voiceover engineering — live validation

## Scope
Candidate integration into Org-Skills; no native Router dispatch or independent human listening claimed. Existing web_legion read-only allowlist unchanged.

- Org-Skills baseline: 45c0b3899bc3a8ddfe45cd48edaae21b67120db5
- Backend: lovemoganna/Edge-TTS-Studio @ 3da3c453331b8e826617ccbdc1c6fa3002ec05c3
- Prior regression: [run 6](https://github.com/lovemoganna/Edge-TTS-Studio/actions/runs/47975170952), both Mandarin female voices passed technical/ASR screening.
- New public script submitted by authenticated owner using GitHub connector: [issue 2](https://github.com/lovemoganna/Edge-TTS-Studio/issues/2).
- Prior issues runs at backend SHA: empty. After submission: unique [run 7](https://github.com/lovemoganna/Edge-TTS-Studio/actions/runs/47975680115), success; [artifact 16130212941](https://github.com/lovemoganna/Edge-TTS-Studio/actions/runs/47975680115/artifacts/16130212941), 830708 bytes.

## Independent deterministic artifact check
Downloaded actual ZIP through GitHub connector. Local Python zipfile CRC check returned None; all entries were flat safe filenames. SHA-256 of ZIP independently matched provider digest:
e5cbb2db0fdd64e7bae97f3ddcf312da47874bffef36252a462aa5b294cef32f

Actual report text SHA-256 matched independently hashed exact Issue body:
a72a740406edde710a738b6b541691c1f8aaeb6810a87d4e3634140893af5e5a

Both file hashes recomputed from bytes and matched reports; local FFmpeg -v error -xerror -i <file> -f null - exited 0 on both.

| File | SHA-256 |
|---|---|
| zh-CN-XiaoxiaoNeural.mp3 | 3a61b6a80def74b0f0050134d12fea84704996333d1b4eb43b35cce7703c48d8 |
| zh-CN-XiaoxiaoNeural-matched.wav | b6c5e10411cf95896cdea4f42db9b9af5cfcd4c62876208bb67154c6ef02523c |

Reports: 18.888 seconds, 24 kHz, matched -20.00 LUFS and -2.76 dBTP; raw CER 36%, OpenCC-normalized CER 0%. Report normalized transcript matches new script ignoring punctuation. These are reported audio/ASR metrics, not human listening. All three reports show passed.

## Compatibility and limits
Only new skill, README index, optional video production reference and this evidence record. No changes to router runtime, adapter contracts, existing video rendering, or default audio settings. No independent model/host Router selection test, durable write adapter, concurrent Issue stress test, private script path or human listening performed. Artifact retention is three days; hashes and run IDs retained here. Do not publish as fully integrated stable release. Rollback: leave candidate branch unmerged or revert candidate commits after merge.
