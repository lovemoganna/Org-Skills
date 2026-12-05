---
name: media-intelligence
description: Acquire authorized public media or process local audio/video; extract timed subtitles, audio and clips, then verify artifacts and derive evidence-based notes. Requires an actual execution host.
---
# Media Intelligence | V0.1.0 candidate

## Contract
Input: authorized HTTPS media URL or a file relative to a dedicated workspace; operation (`download`, `subtitles`, `audio`, `clip`); clip bounds in seconds if needed. Output: verified artifact paths and metadata, or explicit blocked/failed status. No automatic publishing, cookies, credentials, DRM bypass, or arbitrary shell commands.

## Execution
1. Identify the requested deliverable; prefer available timed captions over downloading video when only content analysis is requested.
2. Check the actual host for Python, FFmpeg/FFprobe and, for network acquisition, yt-dlp, supported JavaScript runtime and network egress isolation. Do not claim access based on documentation alone.
3. Execute `media.py` or the `media_task` MCP tool. Network modes default to disabled. The operator must configure isolation before enabling them; never enable this flag merely to bypass a failure.
4. Check returned files independently with FFprobe or inspect timed VTT cues. If no subtitles exist, report the gap; ASR is a separate, not-yet-implemented capability. Do not infer speech from metadata or video title.
5. For analysis, use actual transcript cues and identify source/time ranges; distinguish quotations, paraphrases and interpretation. If the transcript is unavailable, do not fabricate a summary. For Org Mode, return headings, source URL, timestamps and verified findings.
6. Return artifacts, verification evidence, limitations and the next actionable dependency. Stop after a deterministic failure unless the relevant prerequisite changes.

## Invocation
`使用 media-intelligence，提取这个视频的字幕并按时间戳总结：<URL>`
`使用 media-intelligence，将已上传视频的 30–60 秒截成 MP4。`

## Status
Local audio and clip are tested with generated media. Download, real platform captions, MCP connection, and ASR are not accepted as production capabilities until separately exercised. See README.md.
