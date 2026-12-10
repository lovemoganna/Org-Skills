"""Validate contiguous, hash-bound silent render chunks before composition.
Manifest is evidence, not an authorization token. Expected source/config hashes must be trusted independently.
This validator does not prove which source rendered a chunk or that all pixels are semantically correct.
"""
import argparse, hashlib, json, re, subprocess
from pathlib import Path
from fractions import Fraction

def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def validate(manifest,root,expected_source,expected_config,expected_profile):
    root=Path(root).resolve();m=manifest
    require(m.get('schema')==1,'schema mismatch')
    for k,e in [('source_sha256',expected_source),('config_sha256',expected_config)]:
        require(isinstance(e,str) and re.fullmatch(r'[0-9a-f]{64}',e) and m.get(k)==e,k+' mismatch')
    profile=m['profile'];require(profile==expected_profile,'trusted profile mismatch');w,h,fps,N=[profile[k] for k in ('width','height','fps','frames')];require(all(type(x) is int and x>0 for x in (w,h,fps,N)),'invalid profile')
    chunks=m['chunks'];require(isinstance(chunks,list) and chunks,'empty chunks');next_frame=0;seen=set();verified=[]
    for chunk in chunks:
        s,e=chunk['start'],chunk['end_exclusive'];require(type(s) is int and type(e) is int and s==next_frame and s<e<=N,'missing, duplicate, out-of-order or invalid frame range')
        name=chunk['path'];require(isinstance(name,str) and not Path(name).is_absolute(),'invalid chunk path');p=(root/name).resolve();require(p.is_relative_to(root) and p.is_file() and p not in seen,'missing, external or repeated chunk file');seen.add(p)
        require(digest(p)==chunk['sha256'],'chunk digest mismatch')
        d=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_frames','-show_entries','stream=codec_type,width,height,r_frame_rate,nb_frames:frame=best_effort_timestamp_time','-of','json',str(p)]));st=d['streams'];require(len(st)==1 and st[0]['codec_type']=='video','unexpected streams');v=st[0];require((v['width'],v['height'],Fraction(v['r_frame_rate']),int(v['nb_frames']))==(w,h,Fraction(fps),e-s),'chunk media profile mismatch')
        times=[float(x['best_effort_timestamp_time']) for x in d['frames']];require(len(times)==e-s and all(abs(t-i/fps)<.0001 for i,t in enumerate(times)),'invalid chunk timestamps')
        subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(p),'-f','null','-'],check=True)
        verified.append({'start':s,'end_exclusive':e,'sha256':chunk['sha256']});next_frame=e
    require(next_frame==N,'incomplete coverage');return {'status':'verified','profile':profile,'chunks':verified,'total_frames':next_frame,'full_decode':True,'scope':'technical segment integrity only'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);p.add_argument('--root',type=Path,required=True);p.add_argument('--source-sha256',required=True);p.add_argument('--config-sha256',required=True);p.add_argument('--profile',type=Path,required=True,help='trusted independent profile JSON');a=p.parse_args();print(json.dumps(validate(json.loads(a.manifest.read_text()),a.root,a.source_sha256,a.config_sha256,json.loads(a.profile.read_text())),indent=2))
