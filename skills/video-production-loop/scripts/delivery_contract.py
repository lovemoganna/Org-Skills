"""Strict, independently bound technical contract for plain CFR MP4 delivery."""
import hashlib,json,subprocess
from fractions import Fraction
from pathlib import Path

def require(ok,message):
    if not ok:raise ValueError(message)
def digest(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(argv):return subprocess.check_output(argv,stderr=subprocess.PIPE)
def probe_frames(path,selector):
    return json.loads(run(['ffprobe','-v','error','-select_streams',selector,'-show_frames','-show_entries','frame=best_effort_timestamp,nb_samples','-of','json',str(path)]))['frames']
def streamhash(path,selector):
    return run(['ffmpeg','-v','error','-i',str(path),'-map',selector,'-c','copy','-f','streamhash','-hash','sha256','-']).decode().strip().split('=')[-1]
def is_sha(x):return isinstance(x,str) and len(x)==64 and all(c in '0123456789abcdef' for c in x)
def load_contract(path,expected):
    require(is_sha(expected) and digest(path)==expected,'untrusted delivery contract')
    c=json.loads(Path(path).read_text(encoding='utf-8'))
    required={'schema','width','height','fps','frames','audio_mode'};optional={'video_packet_sha256','audio_packet_sha256'}
    require(isinstance(c,dict) and required<=set(c)<=required|optional and type(c['schema']) is int and c['schema']==1,'invalid contract schema')
    require(all(type(c[k]) is int and c[k]>0 for k in ('width','height','fps','frames')),'invalid contract profile')
    require(c['audio_mode'] in ('silent','narration','bgm-only'),'unknown audio mode')
    require(all(is_sha(c[k]) for k in optional&set(c)),'invalid packet digest')
    require(c['audio_mode']!='silent' or 'audio_packet_sha256' not in c,'silent contract cannot bind audio packets')
    return c

def check_contract(video,contract,expected,spec,audio_policy,probe):
    c=load_contract(contract,expected);fps=c['fps'];n=c['frames'];duration=Fraction(n,fps);step=Fraction(1,fps)
    require((spec['width'],spec['height'],spec['fps'],sum(round(s['seconds']*spec['fps']) for s in spec['scenes']))==(c['width'],c['height'],fps,n),'spec differs from independent contract')
    audible=c['audio_mode']!='silent';require(audio_policy==('required' if audible else 'forbidden'),'audio policy differs from contract')
    streams=probe['streams'];vs=[s for s in streams if s['codec_type']=='video'];aa=[s for s in streams if s['codec_type']=='audio']
    require('mp4' in probe['format']['format_name'].split(','),'not MP4 container')
    require(len(vs)==1 and len(aa)==int(audible) and len(streams)==1+int(audible),'unexpected stream inventory')
    v=vs[0];tb=Fraction(v['time_base']);require((v['width'],v['height'],Fraction(v['avg_frame_rate']))==(c['width'],c['height'],Fraction(fps)),'video profile mismatch')
    require(Fraction(v['start_time'])==0 and abs(Fraction(v['duration'])-duration)<=tb,'video stream duration/start mismatch')
    frames=probe_frames(video,'v:0');require(len(frames)==n,'decoded frame count mismatch')
    require(all(abs(Fraction(int(f['best_effort_timestamp']))*tb-i*step)<=tb/2 for i,f in enumerate(frames)),'nonuniform or nonzero video presentation timeline')
    hashes={'video_packet_sha256':streamhash(video,'0:v:0')}
    evidence={'contract_sha256':expected,'video_frame_grid':True,'video_frames':n,'video_time_base':str(tb),'audio_mode_declared':c['audio_mode'],'audio_span':None}
    if audible:
        a=aa[0];atb=Fraction(a['time_base']);sr=int(a['sample_rate']);sample=Fraction(1,sr)
        require(abs(Fraction(a['start_time']))<=sample and abs(Fraction(a['duration'])-duration)<=step,'audio stream does not cover full contract duration')
        af=probe_frames(video,'a:0');require(bool(af),'audio has no decoded frames');cursor=Fraction(0);samples=0
        for f in af:
            count=int(f['nb_samples']);require(count>0 and abs(Fraction(int(f['best_effort_timestamp']))*atb-cursor)<=max(atb,sample),'audio presentation gap or overlap');samples+=count;cursor=Fraction(samples,sr)
        require(abs(cursor-duration)<=step,'decoded audio coverage mismatch')
        hashes['audio_packet_sha256']=streamhash(video,'0:a:0');evidence['audio_span']={'sample_rate':sr,'decoded_samples':samples,'decoded_seconds':float(cursor),'stream_seconds':float(Fraction(a['duration']))}
    for k,h in hashes.items():
        if k in c:require(h==c[k],k+' differs from trusted contract')
    return {**evidence,**hashes,'scope':'plain CFR MP4; full-track audio when required; declared audio mode is not semantic proof'}
