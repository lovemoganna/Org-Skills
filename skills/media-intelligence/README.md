# Media Intelligence candidate

Python 3.11+ and actual FFmpeg/FFprobe binaries required. Use a dedicated workspace containing only authorized input files. The CLI is independent of MCP.

```sh
python media.py --root /path/to/workspace audio sample.mp4
python media.py --root /path/to/workspace clip sample.mp4 --start 1 --end 3
python -m unittest -v test_media
```

For network use on a separate trusted host, install yt-dlp and its recommended JS dependencies per https://github.com/yt-dlp/yt-dlp. For the optional stdio adapter, install FastMCP in a dedicated virtual environment; set MEDIA_WORKSPACE to the dedicated workspace, then run `python server.py`. The adapter is not a hosted ChatGPT connector; registration and a live client handshake are separate tasks. Dependency versions must be selected and locked on that host after compatibility tests.

Network modes are disabled unless MEDIA_NETWORK_ISOLATED=1 is explicitly set by the operator. That flag is an assertion, not an isolation mechanism. Before setting it, enforce outbound firewall/proxy rules denying private, loopback, link-local, metadata and internal addresses, including DNS rebinding and redirects; use a nonprivileged sandbox with no credentials or other user data, resource quotas and process limits. Initial host allowlist alone cannot enforce this. Use only content you are authorized to obtain. Do not expose this stdio tool as a public HTTP endpoint. Local processing also requires trusted media and an isolated workspace; format/protocol restrictions are defense in depth, not a sandbox. Output size validation is not a disk quota. A host must enforce aggregate disk and CPU limits.

Once the network host is ready, test a permitted public fixture with `download` and `subtitles`, including a no-caption negative case. Use actual output bytes, FFprobe duration/streams and VTT cues as evidence. Test the MCP handshake and invocation separately. ASR is intentionally deferred until a model and real audio fixture can be tested; existing captions can be summarized by the calling model. Do not claim production readiness before these checks.

Sources: https://github.com/yt-dlp/yt-dlp and https://ffmpeg.org/ffprobe.html.
