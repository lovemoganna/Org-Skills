"""POSIX single-host checkpoint runner for trusted, frame-addressed silent adapters.
Not a sandbox, distributed scheduler, or aesthetic/semantic validator.
"""
import argparse, contextlib, fcntl, hashlib, json, os, shutil, signal, subprocess, sys, tempfile
from pathlib import Path
from verify_segments import validate, digest, require


def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def hash_obj(x): return hashlib.sha256(canonical(x)).hexdigest()
def sync_dir(p):
    fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)
def sync_file(p):
    with p.open('rb') as f: os.fsync(f.fileno())
def write_json(p,x):
    with p.open('xb') as f: f.write(canonical(x)+b'\n'); f.flush(); os.fsync(f.fileno())
def load(p): return json.loads(p.read_text())
@contextlib.contextmanager
def locked(root):
    root.mkdir(parents=True,exist_ok=True); sync_dir(root.parent)
    with (root/'runner.lock').open('a+b') as f:
        try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: raise ValueError('revision is busy') from None
        # Never unlink the lock inode; an active child inherits this descriptor.
        yield f.fileno()

def input_path(base,name):
    require(isinstance(name,str) and not Path(name).is_absolute(),'relative input path required')
    p=(base/name).resolve();require(p.is_relative_to(base) and p.is_file(),'input absent or outside plan root');return p

def plan_keys(plan,base):
    require(plan.get('schema')==1,'plan schema mismatch');profile=plan['profile'];w,h,fps,n=[profile[k] for k in ('width','height','fps','frames')];require(set(profile)=={'width','height','fps','frames'} and all(type(x) is int and x>0 for x in (w,h,fps,n)),'invalid profile')
    require(isinstance(plan['adapter'],str),'adapter path required');require(isinstance(plan['global_inputs'],dict),'global inputs required')
    require(plan['adapter'] in plan['global_inputs'],'adapter must be hash-bound')
    def verify_inputs(inputs):
        require(isinstance(inputs,dict),'input map required')
        for name,expected in inputs.items(): require(digest(input_path(base,name))==expected,'input digest mismatch: '+name)
    verify_inputs(plan['global_inputs']);keys=[];pos=0
    require(isinstance(plan['segments'],list) and plan['segments'],'segments required')
    for s in plan['segments']:
        a,b=s['start'],s['end_exclusive'];require(type(a) is int and type(b) is int and a==pos and a<b<=n,'invalid segment coverage');verify_inputs(s['inputs'])
        keys.append(hash_obj({'profile':profile,'adapter':plan['adapter'],'global_inputs':plan['global_inputs'],'toolchain':plan['toolchain'],'segment':s}));pos=b
    require(pos==n,'incomplete plan');require(plan['toolchain']==toolchain(),'toolchain mismatch');return keys

def toolchain():
    return {'python':sys.version.split()[0],'ffmpeg':subprocess.check_output(['ffmpeg','-version'],text=True).splitlines()[0],'ffprobe':subprocess.check_output(['ffprobe','-version'],text=True).splitlines()[0],'runner_sha256':digest(Path(__file__).resolve()),'validator_sha256':digest(Path(__file__).resolve().with_name('verify_segments.py'))}

def manifest_for(profile,source,config,chunks): return {'schema':1,'source_sha256':source,'config_sha256':config,'profile':profile,'chunks':chunks}
def check_clip(clip,profile,frames):
    prof={**profile,'frames':frames};h=digest(clip)
    validate(manifest_for(prof,'a'*64,'b'*64,[{'path':clip.name,'start':0,'end_exclusive':frames,'sha256':h}]),clip.parent,'a'*64,'b'*64,prof);return h

def read_receipt(root,i,key,segment,profile,plan_id):
    d=root/f'segment-{i:05d}';r=load(d/'receipt.json');clip=d/'clip.mp4'
    require(r['key']==key and r['plan_id']==plan_id and r['start']==segment['start'] and r['end_exclusive']==segment['end_exclusive'],'receipt identity mismatch')
    require(digest(clip)==r['sha256'],'committed clip digest mismatch');check_clip(clip,profile,segment['end_exclusive']-segment['start']);return r,clip

def frame_hashes(p):
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-map','0:v:0','-f','framemd5','-'],text=True)
    return [line.rsplit(',',1)[-1].strip() for line in raw.splitlines() if line and not line.startswith('#')]

def run_child(argv,fd,timeout):
    with subprocess.Popen(argv,pass_fds=(fd,),start_new_session=True) as p:
        try: rc=p.wait(timeout=timeout)
        except BaseException:
            with contextlib.suppress(ProcessLookupError):os.killpg(p.pid,signal.SIGKILL)
            p.wait();raise
        require(rc==0,'adapter failed: '+str(rc))

def run(plan_path,root,expected_plan,limit=None,timeout=120,parent=None):
    plan_path=Path(plan_path).resolve();base=plan_path.parent;root=Path(root).resolve();plan=load(plan_path);pid=hash_obj(plan);require(pid==expected_plan,'trusted plan digest mismatch');require(limit is None or (type(limit) is int and limit>=0),'invalid segment budget');require(timeout>0,'invalid timeout')
    keys=plan_keys(plan,base);profile=plan['profile'];segments=plan['segments'];source=hash_obj(plan['global_inputs']);rendered=reused=retained=0
    if parent is not None: parent=Path(parent).resolve();require(parent!=root and parent.is_dir(),'invalid parent revision')
    with locked(root) as lock_fd:
        marker=root/'plan.json'
        if marker.exists():require(hash_obj(load(marker))==pid,'revision already bound to another plan')
        else:
            # Publish binding atomically. A crash before replacement leaves only an ignored temp.
            fd,tmp=tempfile.mkstemp(prefix='.plan-',dir=root);os.close(fd);tmp=Path(tmp);tmp.unlink();write_json(tmp,plan);os.replace(tmp,marker);sync_dir(root)
        final=root/'final'
        if final.exists():
            report=load(final/'report.json');require(report['plan_id']==pid and digest(final/'visual.mp4')==report['sha256'],'final receipt mismatch');check_clip(final/'visual.mp4',profile,profile['frames']);return {**report,'rendered_this_call':0,'reused_this_call':0,'retained_this_call':len(segments)}
        # Parent revisions must be complete and immutable to this runner. Copy and verify bytes, never hardlink.
        parent_plan=load(parent/'plan.json') if parent else None
        if parent:
            pp=load(parent/'final'/'report.json');require(pp['plan_id']==hash_obj(parent_plan) and digest(parent/'final'/'visual.mp4')==pp['sha256'],'parent not verified');require(parent_plan['profile']==profile,'parent profile mismatch')
        chunks=[]
        for i,(s,key) in enumerate(zip(segments,keys)):
            d=root/f'segment-{i:05d}';n=s['end_exclusive']-s['start']
            if d.exists():
                r,clip=read_receipt(root,i,key,s,profile,pid);retained+=1
            else:
                if limit is not None and rendered+reused>=limit:return {'status':'partial','plan_id':pid,'committed_frames':s['start'],'rendered_this_call':rendered,'reused_this_call':reused,'retained_this_call':retained}
                temp=Path(tempfile.mkdtemp(prefix='.attempt-',dir=root));clip=temp/'clip.mp4';origin=None
                try:
                    if parent:
                        for j,ps in enumerate(parent_plan['segments']):
                            if (ps['start'],ps['end_exclusive'])!=(s['start'],s['end_exclusive']):continue
                            pk=hash_obj({'profile':parent_plan['profile'],'adapter':parent_plan['adapter'],'global_inputs':parent_plan['global_inputs'],'toolchain':parent_plan['toolchain'],'segment':ps})
                            if pk==key:
                                pr,pc=read_receipt(parent,j,key,ps,profile,hash_obj(parent_plan));shutil.copyfile(pc,clip);require(digest(clip)==pr['sha256'],'parent copy mismatch');origin={'plan_id':pr['plan_id'],'sha256':pr['sha256']};break
                    if origin is None:
                        run_child([sys.executable,str(input_path(base,plan['adapter'])),str(plan_path),str(i),str(clip)],lock_fd,timeout);rendered+=1
                    else:reused+=1
                    require(plan_keys(plan,base)==keys and hash_obj(load(plan_path))==pid,'inputs changed during render');h=check_clip(clip,profile,n);sync_file(clip)
                    r={'plan_id':pid,'key':key,'start':s['start'],'end_exclusive':s['end_exclusive'],'sha256':h,'origin':origin};write_json(temp/'receipt.json',r);sync_dir(temp);os.rename(temp,d);sync_dir(root);clip=d/'clip.mp4'
                except BaseException:
                    # Keep uncommitted attempts for diagnosis; never adopt them on resume.
                    raise
            chunks.append({'path':str(clip.relative_to(root)),'start':s['start'],'end_exclusive':s['end_exclusive'],'sha256':r['sha256']})
        require(plan_keys(plan,base)==keys and hash_obj(load(plan_path))==pid,'inputs changed before composition')
        m=manifest_for(profile,source,pid,chunks);validate(m,root,source,pid,profile)
        stage=Path(tempfile.mkdtemp(prefix='.compose-',dir=root));listing=stage/'concat.txt';listing.write_text(''.join("file '../"+c['path']+"'\n" for c in chunks));out=stage/'visual.mp4'
        run_child(['ffmpeg','-v','error','-nostdin','-n','-f','concat','-safe','0','-i',str(listing),'-c','copy','-movflags','+faststart',str(out)],lock_fd,timeout)
        check_clip(out,profile,profile['frames']);require(frame_hashes(out)==[h for c in chunks for h in frame_hashes(root/c['path'])],'decoded concat frames differ from segments');require(plan_keys(plan,base)==keys and hash_obj(load(plan_path))==pid,'inputs changed during composition');sync_file(out)
        report={'status':'technical_verified','plan_id':pid,'sha256':digest(out),'profile':profile,'manifest':m,'rendered_this_call':rendered,'reused_this_call':reused,'retained_this_call':retained,'scope':'silent track; semantic and audio acceptance separate'}
        write_json(stage/'report.json',report);sync_file(listing);sync_dir(stage);os.rename(stage,final);sync_dir(root);return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('plan',type=Path);p.add_argument('revision',type=Path);p.add_argument('--expected-plan',required=True);p.add_argument('--max-new-segments',type=int);p.add_argument('--timeout',type=int,default=120);p.add_argument('--parent',type=Path);a=p.parse_args();print(json.dumps(run(a.plan,a.revision,a.expected_plan,a.max_new_segments,a.timeout,a.parent),indent=2))
