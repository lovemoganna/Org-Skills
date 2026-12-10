"""R10 fixed proof study using the reusable frame-addressed footage layer."""
import json,sys,subprocess,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from footage import FrameSource,composite,require,digest
plan_path=Path(sys.argv[1]);base=plan_path.parent;p=json.loads(plan_path.read_text());i=int(sys.argv[2]);out=Path(sys.argv[3]);seg=p['segments'][i];profile=p['profile'];cfg=json.loads((base/'source.json').read_text());require(len(seg['inputs'])==1,'one shot input required');shot=json.loads((base/next(iter(seg['inputs']))).read_text());require((shot['start'],shot['end'])==(seg['start'],seg['end_exclusive']),'shot range mismatch');env=json.loads((base/'environment.json').read_text());
require(env['pillow']==__import__('PIL').__version__,'Pillow version mismatch');fontpath=Path(subprocess.check_output(['fc-match','-f','%{file}','Noto Sans CJK SC'],text=True));require(digest(fontpath)==env['font_sha256'],'font hash mismatch')
source=FrameSource(base/'actual-player.mp4',cfg['source']);W,H,FPS=[profile[k] for k in ('width','height','fps')];require((W,H,FPS)==(1920,1080,24),'fixed study profile');fonts={n:ImageFont.truetype(str(fontpath),n) for n in (25,30,37,55,72)}
proc=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-n','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate',str(FPS),'-i','pipe:0','-c:v','libx264','-preset','ultrafast','-crf','18','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
try:
 for f in range(seg['start'],seg['end_exclusive']):
  im=Image.new('RGB',(W,H),'#14252b');d=ImageDraw.Draw(im);idx=composite(im,source,shot,f,FPS);require(idx is not None,'unexpected invisible proof layer');d=ImageDraw.Draw(im)
  d.text((85,68),'EDGE TTS STUDIO  /  FOOTAGE LAB',font=fonts[30],fill='#97c1bd');d.text((85,143),shot['title'],font=fonts[72],fill='#f3eee4');d.text((85,248),shot['description'],font=fonts[30],fill='#b8cecc')
  d.text((85,914),'实际试听页逐帧捕获 · 非实时录屏 · 本片无声',font=fonts[30],fill='#cadbd8');d.text((85,976),f'源帧 {idx:02d} / {source.n-1:02d}    |    输出帧 {f:03d} / {profile["frames"]-1:03d}',font=fonts[25],fill='#93b4b1');d.rectangle((85,1033,1835,1038),fill='#395258');d.rectangle((85,1033,85+int(1750*(f+1)/profile['frames']),1038),fill='#d7ac72');proc.stdin.write(im.tobytes())
 proc.stdin.close();require(proc.wait()==0,'encode failed')
finally:
 if proc.poll() is None:proc.kill();proc.wait()
