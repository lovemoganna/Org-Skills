import argparse,hashlib,json,subprocess,time
from pathlib import Path
from playwright.sync_api import sync_playwright
P=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('mode',choices=['aml','sql']);ap.add_argument('--result',type=Path);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();out=a.out;out.mkdir(parents=True,exist_ok=False)
N=24*(24 if a.mode=='aml' else 26);data=json.loads(a.result.read_text()) if a.result else None
sha=lambda b:hashlib.sha256(b).hexdigest();start=time.monotonic()
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage']);p=b.new_page(viewport={'width':1920,'height':1080},device_scale_factor=1);errs=[];p.on('pageerror',lambda e:errs.append(str(e)));p.route('**/*',lambda r:r.abort());p.set_content((P/'study.html').read_text().replace('/*TRACE_SOURCE*/',(P/'case-trace.js').read_text()));p.evaluate('document.fonts.ready');p.evaluate('x=>window.configure(...x)',[a.mode,data]);
 def frame(f,typ='png'):
  p.evaluate('f=>window.seekFrame(f)',f);return p.screenshot(type=typ,**({'quality':92} if typ=='jpeg' else {}))
 samples=[int(N*x) for x in (.10,.35,.55,.80,.95)];hashes={}
 for f in samples:
  im=frame(f);hashes[f]=sha(im);(out/f'frame-{f}.png').write_bytes(im)
 for f in reversed(samples):assert sha(frame(f))==hashes[f],f
 target=out/'result.mp4';proc=subprocess.Popen(['ffmpeg','-v','error','-n','-f','image2pipe','-framerate','24','-vcodec','mjpeg','-i','pipe:0','-c:v','libx264','-threads','3','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(target)],stdin=subprocess.PIPE)
 try:
  for f in range(N):proc.stdin.write(frame(f,'jpeg'))
  proc.stdin.close();assert proc.wait()==0
 finally:
  if proc.poll() is None:proc.kill();proc.wait()
 b.close();assert not errs,errs
subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(target),'-f','null','-'],check=True)
d=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(target)]));v=d['streams'][0];assert len(d['streams'])==1 and (v['width'],v['height'],v['r_frame_rate'],int(v['nb_frames']))==(1920,1080,'24/1',N)
report={'mode':a.mode,'audio_mode':'silent','full_decode':True,'frames':N,'fps':24,'duration':N/24,'sha256':sha(target.read_bytes()),'source_sha256':sha((P/'study.html').read_bytes()),'trace_sha256':sha((P/'case-trace.js').read_bytes()),'result_sha256':sha(a.result.read_bytes()) if a.result else None,'seek_samples':hashes,'seek_repeat':True,'render_seconds':round(time.monotonic()-start,3),'probe':d};(out/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='probe'}))
