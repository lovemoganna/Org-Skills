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

## Router gate validation (2026-12-08)
Pinned Org-Skills main 45c0b3899bc3a8ddfe45cd48edaae21b67120db5. GitHub connector fetched legion_host.js (blob 3812d81d65da47b68c6b9caaf05f005cb10a79f4), natural_host.js (7af15f51d9e094f4ae08c9dc9f72a27847fec290) and web_legion.js (4db0ce5f1d29d43f1f05c0f75810be63173cf3e4); returned blob pins matched. Executed those sources in the web host with a fixed test selector and explicit read-only adapter. Actual remote candidate Skill read at b1030d4029f61ff0d7d5cd120c6e5abf2763977e returned VERIFIED/direct; separate connector read matched content and blob f7f9086643866fbc4c26a12ac7737e0b44dbc7f8. Trace: EXECUTED/read/SUCCESS/mcp__GitHub__fetch_file.

Three negative web tests passed: reject write registration; reject selection outside approved read scope; reject direct Skill selection. Write sentinel calls: 0. Two additional natural-host fault-injection fixtures passed: absent checkpoint rejected with durable host checkpoint required; mock checkpoint + authorized but unproven sink produced BLOCKED/SINK_ATOMIC_WRITE_REQUIRED. Sentinel calls: 0. These fixtures are not native model routing, durable recovery or live Issue write tests.

Previous candidate CI [run 47975996029](https://github.com/lovemoganna/Org-Skills/actions/runs/47975996029) succeeded. Reopened run7 ZIP: archive digest matched; CRC valid; report and audition SHA-256 matched extracted files; FFmpeg decoded both successfully. No new synthesis needed. GitHub [Issue REST documentation](https://docs.github.com/en/rest/issues/issues?apiVersion=2022-11-28#create-an-issue) does not establish atomic idempotent creation. Do not add sinkAtomic=true based on this evidence.

Verdict: candidate backend and read-only boundary verified; native write route remains blocked by current host capability and unproven sink atomicity. No changes to runtime or production main; no stable release. Next independent host evaluation must establish safe write dispatch and reconciliation without weakening gates. Human listening remains pending.

## Superseding result — scoped web execution (2026-12-08)
The former decision to defer web execution is superseded by the user's explicit web-first requirement. Existing generic read-only entry and multi-step write gates remain intact; a distinct single create-only task path solves this sink-specific constraint without pretending an Issue is idempotent.

- Backend protocol commit [3df6e8c](https://github.com/lovemoganna/Edge-TTS-Studio/commit/3df6e8c342bc00fbe6a0e47b7c4705e7077604da); legacy synthesis regression [run 48079081250](https://github.com/lovemoganna/Edge-TTS-Studio/actions/runs/48079081250): success.
- Actual web runner source commit de2c1bf066be3eee0c31c18a6fa96758ba15e9ce, web_legion.js blob 828785b15d775cb89eeb78b6b616eb77eb0e69e8; loaded with Function in current Chat web tool environment. Host chose one explicit Skill and exact grant using a fixed test selector, not independent general model routing.
- Actual runner created exactly one task [web-voiceover-e2e-20261208-01](https://github.com/lovemoganna/Edge-TTS-Studio/blob/a598d788e3c120571e1c4d2d99299eede4af0f86/requests/web-voiceover-e2e-20261208-01.json), commit a598d788e3c120571e1c4d2d99299eede4af0f86, blob f6c9a13f82164c7da0978ede825e62c32f932897. Exact replay with known commit: SUBMITTED/REUSED_EXISTING_TASK. Different rate with same ID: CONFLICT. Total create calls 1. Later separate tool invocation without known commit recovered the same commit using remote search/read; 0 create calls. This is actual sink recovery, not a full process-crash or concurrent race stress test.
- [Web task run 48079362035](https://github.com/lovemoganna/Edge-TTS-Studio/actions/runs/48079362035) completed success including tests, synthesis and ASR. [Artifact 16175013021](https://github.com/lovemoganna/Edge-TTS-Studio/actions/runs/48079362035/artifacts/16175013021), 447446 bytes, independently downloaded and decoded.
- ZIP SHA-256 167361eb38e70f906fc8b1f2ec1300874abbaeff163314c3b4d018b22fed0f45 matched provider; ZIP CRC and flat paths valid. Request SHA-256 9c8e8549fd2fe97c7870b4b144b11003aae491ed0f4883e4c9761856b73ea5ab and text SHA-256 e728cc0767db81d4a0a48bea9168e625451e1e1a8ecfa1a60adae26051b8fe71 independently recomputed from original input; matched request receipt. ID and commit matched. Both report hashes independently verified and local ffmpeg complete decode exited 0: MP3 47df0ab246801babe851bc9647cdbaec5f12a59d5da642b57c7fa0fb32575461; WAV 985a3d5955b8f7f2d21f1acd9d27662824a0f40b5b40d4285a2e5e51259bf23c. All three reports passed; rate -8%, duration 10.488 seconds, matched -19.99 LUFS, -4.47 dBTP, normalized CER 0.0, raw CER 48.7179% due to script form. Human listening not performed.

Verdict: scoped Chat web runner-to-real-audio path PASS. General model selection, arbitrary multi-step writes, concurrent collision stress, private content, human listening, and workflow-level exactly-once remain outside verified scope. The public task JSON persists in Git history; only explicitly public content permitted. Candidate PR still requires regression CI and normal release decision; no automatic merge.

## Concurrent creation and recovery regression (2026-12-08)
- Previous head f4f186ebaf9ffa9c6f29ac87868288debaaee581: all three CI runs passed (48080268204, 48080268217, 48080268382).
- Real concurrency experiment: two independently instantiated webTaskLegion runners, barrier ensured both observed the same path absent before dispatch. Both invoked actual GitHub create_file for identical public task web-voiceover-race-20261208-02. Exactly one accepted (commit 2e3887964d82474a35b940449c2b6e04f1a89a44); second rejected HTTP 422 (sha wasn't supplied). The loser observed correct blob 2e287175eef1715863dfa3e80d3b2b4797b2c6cf but returned RECORDED_COMMIT_UNRESOLVED. Search indexing delay is a plausible explanation; exact provider cause was not measured.
- Minimal fix commit 21a795e8ccf06c7df843af99f3b400804df43cb5: first verify matching branch HEAD when no known SHA; then fallback history search. Explicit recoverOnly rejects missing path without creation. Replayed real losing-task recovery with search stubbed empty: SUBMITTED, same commit, zero writes, zero search calls. Missing-path recovery: UNKNOWN, zero writes. This combines real remote reads with injected index absence; not a second concurrent creation experiment.
- Actual workflow [48081017941](https://github.com/lovemoganna/Edge-TTS-Studio/actions/runs/48081017941) success; [artifact 16176414188](https://github.com/lovemoganna/Edge-TTS-Studio/actions/runs/48081017941/artifacts/16176414188). ZIP independently verified SHA-256 9191049750790221156045e1971eafc2be78092fd307955c2529f7341b912959; CRC valid, flat paths. Independently recomputed exact request and text hashes 104875fc478965db96fe1e21f5526317bb3f9e20a443a1656483bad76b48cfb4 / 3a0c08bec3090805d395b47187c303d5a620dec46e1d9a96d9d96464b0761d6b; matched receipt; four audio file hashes and complete local FFmpeg decodes passed. Both female voices normalized CER 0 and matched -20.01 LUFS. Human listening pending.
- Scope: actual same-ID two-worker collision and remote recovery with index fault. No claim of broad concurrency stress, provider event exactly-once, general autonomous skill selection or private input support. GitHub official docs: https://docs.github.com/en/rest/repos/contents and https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs . Human reruns are a distinct action; not proven deduplicated.
