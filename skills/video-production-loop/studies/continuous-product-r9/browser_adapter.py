"""Trusted OPENER time-addressed Canvas adapter for R8; no external requests.
Supports a configured canvas project, not arbitrary webpages or all GSAP projects.
"""
import base64,hashlib,json,subprocess,sys
from pathlib import Path
from playwright.sync_api import sync_playwright

def runtime():
    fonts={}
    for name in ('Noto Sans CJK SC','Noto Serif CJK SC','DejaVu Sans Mono'):
        p=Path(subprocess.check_output(['fc-match','-f','%{file}',name],text=True));fonts[name]=hashlib.sha256(p.read_bytes()).hexdigest()
    return {'chromium':subprocess.check_output(['/usr/bin/chromium','--version'],text=True).strip(),'fonts':fonts}
def render(plan_path,index,target):
    plan_path=Path(plan_path).resolve();root=plan_path.parent;plan=json.loads(plan_path.read_text());seg=plan['segments'][index];p=plan['profile'];w,h,fps,n=[p[k] for k in ('width','height','fps','frames')]
    if runtime()!=json.loads((root/'environment.json').read_text()):raise ValueError('browser/font fingerprint mismatch')
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage']);pg=b.new_page(viewport={'width':w,'height':h},device_scale_factor=1);errors=[];pg.on('pageerror',lambda e:errors.append(str(e)));pg.route('**/*',lambda r:r.abort())
        try:
            pg.set_content((root/'scene.html').read_text());pg.evaluate('d=>window.configure(d)',json.loads((root/'input.json').read_text()));pg.evaluate('document.fonts.ready');pg.wait_for_function('window.OPENER?.ready===true');assert pg.evaluate('()=>[OPENER.W,OPENER.H,OPENER.DURATION]')==[w,h,n/fps]
            def frame(f):
                v=pg.evaluate('async t=>{await OPENER.seekFrame(t);const c=document.getElementById("canvas");if(c.width!==OPENER.W||c.height!==OPENER.H)throw Error("canvas profile mismatch");return c.toDataURL("image/jpeg",.94).split(",")[1]}',f/fps)
                if errors:raise RuntimeError(str(errors))
                return base64.b64decode(v)
            sample=seg['start'];expected=frame(sample);frame(seg['end_exclusive']-1)
            if frame(sample)!=expected:raise ValueError('reverse seek mismatch')
            proc=subprocess.Popen(['ffmpeg','-v','error','-n','-f','image2pipe','-framerate',str(fps),'-vcodec','mjpeg','-i','pipe:0','-c:v','libx264','-threads','3','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(target)],stdin=subprocess.PIPE)
            try:
                for f in range(seg['start'],seg['end_exclusive']):proc.stdin.write(frame(f))
                proc.stdin.close();assert proc.wait()==0
            finally:
                if proc.poll() is None:proc.kill();proc.wait()
        finally:b.close()
if __name__=='__main__':render(sys.argv[1],int(sys.argv[2]),sys.argv[3])
