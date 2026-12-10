"""Actual Chromium presentation test; automated responses are never human evidence."""
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'creative-review-r13'))
from review_gate import validate_manifest,assess

def require(ok,msg):
    if not ok:raise AssertionError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def fixture(root):
    media={};pairs=[];(root/'media').mkdir()
    for i,c in enumerate(('red','green','blue','yellow')):
        token=f'{i+1:012x}';f=root/'media'/f'{token}.mp4'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',f'color=c={c}:s=320x180:r=24','-frames:v','48','-c:v','libx264','-pix_fmt','yuv420p',str(f)],check=True)
        media[token]={'file':f'media/{token}.mp4','sha256':sha(f.read_bytes()),'frames':48,'duration':2,'audio_sha256':None}
    for i in range(2):pairs.append({'id':str(i),'title':'Synthetic fixture','tokens':list(media)[i*2:i*2+2],'duration':2,'audio':False,'axes':['clarity']})
    f=root/'manifest.json';f.write_text(json.dumps({'schema':1,'session':'synthetic-player','media':media,'pairs':pairs},separators=(',',':')));return f,sha(f.read_bytes())

def run(mp,h):
    m=validate_manifest(mp,h);files=[str(mp.parent/v['file']) for v in m['media'].values()];raw=mp.read_text();html=(R/'review-template.html').read_text().replace('/*MANIFEST*/null',raw).replace('MANIFEST_DIGEST',h)
    expected_dims={}
    for token,v in m['media'].items():
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','json',str(mp.parent/v['file'])]))['streams'][0];expected_dims[token]=(probe['width'],probe['height'])
    with sync_playwright() as pw:
        exe=os.environ.get('REVIEW_CHROME') or shutil.which('chromium') or shutil.which('google-chrome');require(exe,'Chromium unavailable')
        b=pw.chromium.launch(executable_path=exe,headless=True,args=['--no-sandbox']);p=b.new_page(viewport={'width':840,'height':900},accept_downloads=True);errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.route('**/*',lambda r:r.abort());p.set_content(html)
        native=p.evaluate('Boolean(globalThis.crypto?.subtle)')
        for size in (0,3,55,56,63,64,65,127,128):
            buf=bytes(i%256 for i in range(size));require(p.evaluate('a=>sha256Fallback(Uint8Array.from(a).buffer)',list(buf))==sha(buf),'fallback vector')
        p.locator('#files').set_input_files(files[:1]);p.wait_for_function("document.querySelector('#assetstatus').textContent.startsWith('未切换素材')");require('全部' in p.locator('#assetstatus').inner_text(),'incomplete selection')
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/Path(files[0]).name;f.write_bytes(b'tampered');p.locator('#files').set_input_files([str(f)]+files[1:]);p.wait_for_function("document.querySelector('#assetstatus').textContent.includes('SHA-256 不匹配')")
        p.locator('#files').set_input_files(files);p.wait_for_function("document.querySelector('#assetstatus').textContent.startsWith('本地素材已全部核验')",timeout=60000)
        p.locator('#reviewer').fill('automated-test');p.locator('#device').fill('headless Chromium; NOT human');seen=[]
        for i in range(len(m['pairs'])):
            for side in ('a','b'):
                p.locator('#'+side).click();p.wait_for_function("document.querySelector('#video').readyState>=2 && document.querySelector('#video').videoWidth>0",timeout=10000)
                result=p.evaluate('''async()=>{const v=document.querySelector('#video');v.muted=true;const target=Math.min(1.25,v.duration/2);v.currentTime=target;await new Promise((resolve,reject)=>{if(!v.seeking)return resolve();const timer=setTimeout(()=>reject(Error('seek timeout')),5000);v.addEventListener('seeked',()=>{clearTimeout(timer);resolve()},{once:true})});await v.play();const frame=await new Promise((resolve,reject)=>{const t=setTimeout(()=>reject(Error('frame timeout')),5000);v.requestVideoFrameCallback((_,m)=>{clearTimeout(t);resolve({mediaTime:m.mediaTime,presentedFrames:m.presentedFrames})})});v.pause();const c=document.createElement('canvas');c.width=64;c.height=36;const ctx=c.getContext('2d');ctx.drawImage(v,0,0,64,36);const data=ctx.getImageData(0,0,64,36).data;return {duration:v.duration,width:v.videoWidth,height:v.videoHeight,frame,target,nonBlack:data.some((x,i)=>i%4!==3&&x>10),blob:v.getAttribute('src').startsWith('blob:'),token:document.querySelector('#playing').textContent.split('/').at(-1).replace('.mp4','')}}''')
                require(result['blob'] and result['frame']['presentedFrames']>0 and result['nonBlack'],'no actual presented frame');require(abs(result['frame']['mediaTime']-result['target'])<.6,'wrong seek');require((result['width'],result['height'])==expected_dims[result['token']] and abs(result['duration']-m['media'][result['token']]['duration'])<.05,'profile mismatch');seen.append(result)
            p.locator('#next').click()
        with p.expect_download() as dl:p.locator('#download').click()
        response=json.loads(Path(dl.value.path()).read_text());response['origin']='synthetic_test';report=assess(m,h,response);require(report['human_self_report_count']==0 and not report['delivery_verified'],'false acceptance');require({x['token'] for x in seen}==set(m['media']) and not errors,'coverage/errors')
        p.locator('#back').click();old=p.locator('#video').get_attribute('src');p.locator('#files').set_input_files(files[:1]);p.wait_for_function("document.querySelector('#assetstatus').textContent.startsWith('未切换素材')");require(p.locator('#video').get_attribute('src')==old,'bad replacement');b.close()
    return {'manifest_sha256':h,'actual_presented_media':seen,'native_sha_available':native,'fallback_vectors':9,'all_media_sha_verified':len(m['media']),'incomplete_rejected':True,'tampered_rejected':True,'failed_replacement_retains_prior':True,'synthetic_export_validated':True,'human_reviews':0,'errors':errors,'scope':'browser decoded frames; not full viewing, audio listening, or user-device validation'}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--manifest',type=Path);a.add_argument('--expected');a.add_argument('--report',type=Path);args=a.parse_args()
    if args.manifest:
        require(args.expected,'trusted manifest digest required');r=run(args.manifest,args.expected)
    else:
        with tempfile.TemporaryDirectory() as tmp: r=run(*fixture(Path(tmp)))
    if args.report:args.report.write_text(json.dumps(r,ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in r.items() if k!='actual_presented_media'},ensure_ascii=False));print('presented media',len(r['actual_presented_media']))
