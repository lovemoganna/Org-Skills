# Orbital archive study — R11

See ../../references/composition-r11.md and ../../references/render-engine-study.md. Original NASA files and normalized media, actual plans and receipts are in conversation evidence bundle, not Git. Credit NASA Johnson, 2016, https://svs.gsfc.nasa.gov/30771. Verify original hashes; educational/informational use subject to media terms.

Copy unchanged R8 render_runner.py and verify_segments.py from ../../scripts/ into this project. Required Python, Pillow, FFmpeg/ffprobe, fontconfig and Noto Sans CJK SC. Normalize originals:
```sh
ffmpeg -v error -xerror -ss 18 -i a-original.mp4 -map 0:v:0 -an -vf 'fps=12,scale=960:540:force_original_aspect_ratio=decrease,pad=960:540:(ow-iw)/2:(oh-ih)/2,setsar=1' -frames:v 72 -c:v libx264 -pix_fmt yuv420p a.mp4
ffmpeg -v error -xerror -ss 22 -i b-original.mp4 -map 0:v:0 -an -vf 'fps=12,scale=960:540:force_original_aspect_ratio=decrease,pad=960:540:(ow-iw)/2:(oh-ih)/2,setsar=1' -frames:v 72 -c:v libx264 -pix_fmt yuv420p b.mp4
python test_composition.py
python make_plan.py
```
This generates V2. Review the actual plan and retain trusted plan digest independently, then use R8. For V3 use separate input directory with the same relative paths and replace shot-a.json with shot-a-revised.json; regenerate plan with python make_plan.py plan.json, use completed V2 --parent. No cross-environment byte equality claim. Small CI tests require no external media.
