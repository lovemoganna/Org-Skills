"""Fault injection with real FFmpeg media; no credentials/network."""
import copy,json,os,signal,subprocess,sys,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
# Repository layout is scripts/ and tests/; local evidence bundle is flat.
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from render_runner import run,hash_obj,digest,toolchain,frame_hashes
RUNNER=Path(sys.modules['render_runner'].__file__)
ADAPTER='''import json,os,sys,time,subprocess
from pathlib import Path
p=Path(sys.argv[1]);i=int(sys.argv[2]);out=Path(sys.argv[3]);s=json.loads(p.read_text())['segments'][i]
if os.environ.get('FAULT_SEG')==str(i):
    (p.parent/'started').write_text(str(os.getpid()))
    time.sleep(2.5)
    if os.environ.get('FAULT_KIND')=='exit':sys.exit(37)
color=(p.parent/next(iter(s['inputs']))).read_text().strip()
subprocess.run(['ffmpeg','-v','error','-n','-f','lavfi','-i',f'color=c={color}:s=96x64:r=24','-frames:v',str(s['end_exclusive']-s['start']),'-c:v','libx264','-pix_fmt','yuv420p',str(out)],check=True)
'''
def reject(fn,word):
    try:fn()
    except (ValueError,subprocess.TimeoutExpired) as e:assert word in str(e),(word,str(e))
    else:raise AssertionError('accepted '+word)
def wait_marker(p):
    for _ in range(400):
        if p.exists():return
        time.sleep(.01)
    raise AssertionError('worker did not start')
def main():
    tests=[]
    def ok(name):tests.append(name);print('PASS',name,flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp);(base/'adapter.py').write_text(ADAPTER)
        for k,c in enumerate(['red','green','blue']):(base/f'c{k}.txt').write_text(c)
        def create_plan(name,colors,counts=(24,24,24)):
            pos=0;segments=[]
            for color,count in zip(colors,counts):
                segments.append({'start':pos,'end_exclusive':pos+count,'inputs':{color:digest(base/color)}});pos+=count
            p={'schema':1,'adapter':'adapter.py','toolchain':toolchain(),'profile':{'width':96,'height':64,'fps':24,'frames':pos},'global_inputs':{'adapter.py':digest(base/'adapter.py')},'segments':segments}
            path=base/name;path.write_text(json.dumps(p));return path,hash_obj(p)
        plan,pid=create_plan('plan.json',['c0.txt','c1.txt','c2.txt']);root=base/'job'
        reject(lambda:run(plan,root,'0'*64),'trusted plan digest mismatch');ok('wrong trusted plan rejected')
        a=run(plan,root,pid,limit=1);assert a['committed_frames']==24 and a['rendered_this_call']==1;first=digest(root/'segment-00000'/'clip.mp4');ok('bounded first checkpoint')
        # Actual process death while second adapter is running. Child inherits flock.
        env={**os.environ,'FAULT_SEG':'1','FAULT_KIND':'sleep'}
        args=[sys.executable,str(RUNNER),str(plan),str(root),'--expected-plan',pid]
        p=subprocess.Popen(args,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);wait_marker(base/'started');p.kill();assert p.wait()==-signal.SIGKILL
        reject(lambda:run(plan,root,pid),'revision is busy');ok('SIGKILL runner; inherited lock rejects second writer')
        # The child finishes its uncommitted temp; it cannot publish a checkpoint after parent death.
        for _ in range(100):
            try:
                a=run(plan,root,pid,limit=0);break
            except ValueError as e:
                if 'revision is busy' not in str(e):raise
                time.sleep(.05)
        else:raise AssertionError('lock did not recover')
        assert a['committed_frames']==24 and not (root/'segment-00001').exists();assert list(root.glob('.attempt-*'));ok('orphan attempt ignored; lock recoverable')
        a=run(plan,root,pid);assert a['rendered_this_call']==2 and a['retained_this_call']==1 and digest(root/'segment-00000'/'clip.mp4')==first;assert len(frame_hashes(root/'final'/'visual.mp4'))==72;ok('resume only missing segments; actual 72 frames')
        a2=run(plan,root,pid);assert a2['sha256']==a['sha256'] and a2['rendered_this_call']==0;ok('completed run idempotent')
        (base/'new.txt').write_text('yellow');rev,rid=create_plan('rev.json',['c0.txt','new.txt','c2.txt']);out=base/'revision'
        b=run(rev,out,rid,parent=root);assert b['reused_this_call']==2 and b['rendered_this_call']==1;assert digest(out/'segment-00000'/'clip.mp4')==first;assert digest(root/'final'/'visual.mp4')==a['sha256'];assert frame_hashes(out/'final'/'visual.mp4')[:24]==frame_hashes(root/'final'/'visual.mp4')[:24];assert frame_hashes(out/'final'/'visual.mp4')[24:48]!=frame_hashes(root/'final'/'visual.mp4')[24:48];assert frame_hashes(out/'final'/'visual.mp4')[48:]==frame_hashes(root/'final'/'visual.mp4')[48:];ok('localized revision 2/3 reused; untouched decoded frames exact')
        reject(lambda:run(rev,root,rid),'revision already bound');ok('immutable revision binding')
        corrupt=base/'corrupt';run(plan,corrupt,pid,limit=1);(corrupt/'segment-00000'/'clip.mp4').write_bytes(b'broken');reject(lambda:run(plan,corrupt,pid),'committed clip digest mismatch');ok('corrupted committed segment fails closed')
        bad=base/'timeout';os.environ['FAULT_SEG']='0';os.environ['FAULT_KIND']='sleep'
        try:reject(lambda:run(plan,bad,pid,timeout=.2),'timed out')
        finally:os.environ.pop('FAULT_SEG');os.environ.pop('FAULT_KIND')
        assert not (bad/'segment-00000').exists();ok('adapter timeout cannot commit')
        a3=run(plan,bad,pid,limit=1);assert a3['committed_frames']==24;ok('timeout recovery')
        (base/'c0.txt').write_text('pink');reject(lambda:run(plan,root,pid),'input digest mismatch');ok('source changed rejects even completed run')
    print(json.dumps({'passed':len(tests),'tests':tests}))
if __name__=='__main__':main()
