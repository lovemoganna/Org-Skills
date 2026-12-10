"""Trusted adapter for the exact R7 Canvas product study, per-frame, no network."""
import base64,json,subprocess,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
plan=Path(sys.argv[1]).resolve();root=plan.parent;d=json.loads(plan.read_text());seg=d['segments'][int(sys.argv[2])];target=Path(sys.argv[3]);profile=d['profile'];assert profile['width']==1920 and profile['height']==1080 and profile['fps']==24 and profile['frames']==480
D=json.loads((root/'input.json').read_text());scene=(root/'scene.html').read_text()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage']);pg=b.new_page(viewport={'width':1920,'height':1080},device_scale_factor=1);pg.route('**/*',lambda r:r.abort());errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.set_content(scene);pg.evaluate('document.fonts.ready');pg.evaluate('d=>window.configure(d)',D)
 def frame(f):return base64.b64decode(pg.evaluate("f=>{window.seekFrame(f);return document.getElementById('canvas').toDataURL('image/jpeg',.94).split(',')[1]}",f))
 proc=subprocess.Popen(['ffmpeg','-v','error','-n','-f','image2pipe','-framerate','24','-vcodec','mjpeg','-i','pipe:0','-c:v','libx264','-threads','3','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(target)],stdin=subprocess.PIPE)
 try:
  for f in range(seg['start'],seg['end_exclusive']):proc.stdin.write(frame(f))
  proc.stdin.close();assert proc.wait()==0
 finally:
  if proc.poll() is None:proc.kill();proc.wait()
 assert not errs,errs;b.close()
