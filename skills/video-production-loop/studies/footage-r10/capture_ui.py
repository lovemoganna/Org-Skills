"""Capture actual archived player page at explicit audio timestamps, not realtime screen recording."""
import json, subprocess, hashlib, base64
from pathlib import Path
from playwright.sync_api import sync_playwright
P=Path(__file__).resolve().parent
out=P/'actual-player.mp4'; assert not out.exists()
pagefile=P/'actual-page/index.html'; mp3=P/'actual-page/zh-CN-YunxiNeural.mp3'
html=pagefile.read_text().replace('preload="none" src="zh-CN-YunxiNeural.mp3"','preload="auto" src="data:audio/mpeg;base64,'+base64.b64encode(mp3.read_bytes()).decode()+'"')
N=60; FPS=12; times=[]
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);p=b.new_page(viewport={'width':960,'height':540},device_scale_factor=1);p.route('**/*',lambda r:r.abort());errs=[];p.on('pageerror',lambda e:errs.append(str(e)));p.set_content(html);p.evaluate('document.fonts.ready');p.wait_for_function('document.querySelector("audio").readyState >= 2');
 proc=subprocess.Popen(['ffmpeg','-v','error','-n','-f','image2pipe','-framerate',str(FPS),'-vcodec','png','-i','pipe:0','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-threads','2',str(out)],stdin=subprocess.PIPE)
 try:
  for f in range(N):
   t=f/FPS
   actual=p.evaluate('''async t=>{let a=document.querySelector('audio');a.pause();if(Math.abs(a.currentTime-t)>0.00001){await new Promise((ok,bad)=>{let timer=setTimeout(()=>{a.removeEventListener('seeked',done);bad(Error('audio seek timeout'))},3000);function done(){clearTimeout(timer);ok()}a.addEventListener('seeked',done,{once:true});a.currentTime=t;});}if(a.seeking||Math.abs(a.currentTime-t)>.002)throw Error('audio position mismatch');return a.currentTime;}''',t)
   times.append(actual);proc.stdin.write(p.screenshot())
  proc.stdin.close();assert proc.wait()==0
 finally:
  if proc.poll() is None:proc.kill();proc.wait()
 assert not errs,errs;b.close()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
(P/'capture-report.json').write_text(json.dumps({'method':'actual archived HTML, original audio embedded for offline capture; seeked paused player; not realtime screen recording or new synthesis','html_sha256':sha(pagefile),'audio_sha256':sha(mp3),'video_sha256':sha(out),'frames':N,'fps':FPS,'max_seek_error':max(abs(t-i/FPS) for i,t in enumerate(times)),'times':times},indent=2))
