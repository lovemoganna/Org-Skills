# BGM Library

Canonical index: [catalog.json](catalog.json). 18 verified MP3s, 3 composers. The index contains official download URLs, source pages, attribution, SHA-256, EBU R128 integrated loudness/LRA/true peak, scenario tags and review status. This is a source-linked library, not a claim that binaries are hosted here.

## Selection & usage

- User-specified music overrides automatic selection. In silent mode do not select BGM.
- Read the current catalog; filter by scene, mood, narration compatibility and permitted use. Tags are editorial candidates, not listening judgments.
- Prefer a stable low-LRA candidate under narration; high-LRA tracks need segment-specific ducking and audition. For narration, start with BGM around -30 LUFS (not an acceptance threshold); compute gain against measured loudness. Check the final mix and speech intelligibility, not just input values.
- Retrieve from the official URL only, or a verified local copy. Compare SHA-256 and decode with FFmpeg before use. A mismatch blocks automatic use until source identity is reviewed. Never silently substitute a track.
- Store attribution in the video source/credits and publication description when applicable. Record track ID, source, hash, selected segment, applied gain and actual final mix checks.
- Keep original bytes unchanged. Do not reupload standalone music with hold status; Scott Buckley and Audionautix have additional standalone-use wording on their licensing pages. Only add release URLs after explicit permission review and actual upload verification. Do not claim releases exist yet.
- Repeated uploads: verify full decode, hash and duration; deduplicate by hash and artist/title, use stable lowercase English style--title--artist filenames, preserve original title, verify license and update catalog without dropping entries. Do not treat technical tests as listening review.

License evidence: [Scott Buckley](https://www.scottbuckley.com.au/library/using-this-music), [Incompetech](https://incompetech.com/music/royalty-free/licenses/), [Audionautix](https://audionautix.com/creative-commons-music), [Audionautix FAQ](https://audionautix.com/faqs.php).

## Status

18/18 uploaded files passed SHA-256 comparison and full decode. 14 standalone mirror holds; 4 eligible with attribution but no Release asset uploaded. All 18 have official source references; current runtime retrieval and subjective listening remain unverified. Do not interpret source-linked entries as a completed online binary mirror.
