"""Bounded, frame-addressed narration mixer. Technical review, not listening or forced alignment."""
import argparse, array, hashlib, json, math, re, subprocess, sys, wave
from pathlib import Path
from fractions import Fraction

SR=48000

def need(ok,msg):
    if not ok: raise ValueError(msg)
def sha(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def objsha(o): return hashlib.sha256(json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def valid_digest(x): return isinstance(x,str) and re.fullmatch(r'[a-f0-9]{64}',x) is not None
def confined(root,name):
    need(isinstance(name,str) and not Path(name).is_absolute(),'invalid input path'); p=(root/name).resolve()
    need(p.is_relative_to(root) and p.is_file(),'missing/external input'); return p
def run(*args): return subprocess.check_output(args,timeout=90)
def decode(p):
    a=array.array('f'); a.frombytes(run('ffmpeg','-v','error','-xerror','-i',str(p),'-map','0:a:0','-ac','1','-ar',str(SR),'-f','f32le','-'))
    if sys.byteorder!='little': a.byteswap()
    need(len(a)>0 and all(math.isfinite(v) for v in a),'invalid audio');return a
def rms(a):return math.sqrt(sum(v*v for v in a)/max(1,len(a)))
def db(v):return 20*math.log10(max(v,1e-12))
def sample_at(f,fps):return f*SR//fps

def validate(plan,report,root,expected):
    root=Path(root).resolve();need(valid_digest(expected) and objsha(plan)==expected,'trusted plan mismatch')
    need(plan.get('version')==1,'bad version');fps=plan['fps'];n=plan['frames'];need(type(fps) is int and type(n) is int and fps>0 and SR%fps==0 and 0<n<=fps*120,'unsupported frame grid')
    video=confined(root,plan['video']);need(sha(video)==plan['video_sha256'],'video digest mismatch')
    streams=json.loads(run('ffprobe','-v','error','-show_streams','-of','json',str(video)))['streams'];need(len(streams)==1 and streams[0]['codec_type']=='video','expected silent visual track');v=streams[0];need(Fraction(v['r_frame_rate'])==fps and int(v['nb_frames'])==n and abs(float(v['duration'])-n/fps)<.001,'visual profile mismatch')
    rp=confined(root,plan['asr_report']);need(sha(rp)==plan['asr_sha256'] and json.loads(rp.read_text())==report,'ASR digest mismatch')
    need(report['voice']==plan['voice'],'voice mismatch')
    shots=plan['shots'];last=0;shotmap={}
    for s in shots:
        a,b=s['start'],s['end'];need(type(a) is int and type(b) is int and a==last and a<b<=n and s['id'] not in shotmap and s['kind'] in ('shot','transition'),'invalid shot coverage');shotmap[s['id']]=s;last=b
    need(last==n,'incomplete shot coverage')
    rows=report['cues'];need(len(rows)==len(plan['cues']) and len(rows)>0,'missing cue evidence');byid={c['id']:c for c in rows};need(len(byid)==len(rows),'duplicate evidence ID')
    result=[];lastend=0;seen=set()
    for c in plan['cues']:
        ident=c['id'];need(ident not in seen and ident in byid,'duplicate/missing cue');seen.add(ident);r=byid[ident];s=shotmap.get(c['shot']);need(s is not None and s['kind']=='shot','narration must map to stable shot')
        a=c['start_frame'];need(type(a) is int and s['start']<=a<s['end'],'cue outside shot')
        text=c['text'];need(isinstance(text,str) and text.strip() and len(text)<=80 and text==r['text'] and hashlib.sha256(text.encode()).hexdigest()==r['text_sha256'],'reference text mismatch')
        p=confined(root,c['audio']);need(c['audio']==r['file'] and c['sha256']==r['sha256']==sha(p),'audio binding mismatch')
        data=decode(p);start=sample_at(a,fps);end=start+len(data);need(start>=lastend and end<=sample_at(s['end'],fps),'narration overlaps or crosses shot boundary')
        need(abs(len(data)/SR-r['duration'])<=.03,'decoded duration mismatch')
        segments=r['segments'];need(bool(segments),'missing ASR segments');x=min(z['start'] for z in segments);y=max(z['end'] for z in segments);need(math.isfinite(x) and math.isfinite(y) and 0<=x<y<=len(data)/SR+.03,'invalid estimated speech bounds')
        lo=start+int(x*SR);hi=min(end,start+math.ceil(y*SR));need(lo<hi,'empty speech interval')
        cap0=max(a,lo//(SR//fps));cap1=min(s['end'],math.ceil(hi/(SR//fps)));need(cap0<cap1,'empty caption')
        # ASR gate is scoped review, not human audition; retain all model differences.
        need(type(r['edit_distance']) is int and type(r['reference_chars']) is int and 0<=r['edit_distance'] and r['reference_chars']>0 and math.isclose(r['cer'],r['edit_distance']/r['reference_chars'],abs_tol=1e-9),'invalid CER evidence')
        result.append((c,r,data,start,end,lo,hi,cap0,cap1));lastend=end
    return video,result

def write_wav(p,a):
    pcm=array.array('h',(round(max(-1,min(.999969,v))*32768) for v in a));
    if sys.byteorder!='little':pcm.byteswap()
    with wave.open(str(p),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes(pcm.tobytes())
def loudness(p):
    s=subprocess.run(['ffmpeg','-hide_banner','-i',str(p),'-af','loudnorm=print_format=json','-f','null','-'],capture_output=True,text=True,check=True,timeout=60).stderr
    m=re.search(r'\{\s*"input_i".*?\}',s,re.S);need(m is not None,'no loudness measurement');d=json.loads(m.group());return {k:float(d[k]) for k in ('input_i','input_tp','input_lra')}
def mix(plan,report,root,out,expected):
    video,rows=validate(plan,report,root,expected);out=Path(out);out.mkdir(parents=True,exist_ok=False)
    fps=plan['fps'];N=sample_at(plan['frames'],fps);voice=array.array('f',[0])*N;marks=[];caps=[]
    # independently chosen study targets; not a universal standard.
    for c,r,a,start,end,lo,hi,cf0,cf1 in rows:
        active=a[lo-start:hi-start];gain=min(10**(-20/20)/max(rms(active),1e-9),10**(-3/20)/max(max(map(abs,a)),1e-9));need(rms(active)>1e-4,'silent narration')
        for j,v in enumerate(a):voice[start+j]=v*gain
        marks.append((lo,hi));caps.append({'id':c['id'],'text':c['text'],'shot':c['shot'],'audio_start_sample':start,'audio_end_sample':end,'speech_start_sample':lo,'speech_end_sample':hi,'caption_start_frame':cf0,'caption_end_frame':cf1,'cer':r['cer'],'gain_db':db(gain)})
    # Original deterministic harmonic texture, no external music or source clip audio.
    bed=array.array('f');ducked=array.array('f');attack=int(.12*SR);release=int(.22*SR);minimum=10**(-12/20)
    for i in range(N):
        t=i/SR;edge=min(1,t/.4,(N/SR-t)/.6);base=.046*edge*(math.sin(2*math.pi*110*t)+.35*math.sin(2*math.pi*164.81*t+.2)+.23*math.sin(2*math.pi*220*t+.8))
        g=1.
        for lo,hi in marks:
            if lo<=i<hi:q=minimum
            elif lo-attack<=i<lo:q=1-(1-minimum)*(i-(lo-attack))/attack
            elif hi<=i<hi+release:q=minimum+(1-minimum)*(i-hi)/release
            else:q=1.
            g=min(g,q)
        bed.append(base);ducked.append(base*g)
    base_mix=array.array('f',(x+y for x,y in zip(voice,bed)));mix=array.array('f',(x+y for x,y in zip(voice,ducked)))
    need(max(map(abs,mix))<.98,'mix peak unsafe');metrics=[]
    for lo,hi in marks:
        v=rms(voice[lo:hi]);b=rms(bed[lo:hi]);d=rms(ducked[lo:hi]);metrics.append({'before_db':db(v/b),'after_db':db(v/d),'duck_db':db(d/b)});need(db(v/d)>=15,'speech/background ratio below study minimum')
    for name,a in [('voice',voice),('background-original',bed),('background-ducked',ducked),('baseline-mix',base_mix),('mix',mix)]:write_wav(out/(name+'.wav'),a)
    def ts(f):
        ms=round(f*1000/fps);return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'
    (out/'captions.srt').write_text('\n\n'.join(f"{i+1}\n{ts(c['caption_start_frame'])} --> {ts(c['caption_end_frame'])}\n{c['text']}" for i,c in enumerate(caps))+'\n',encoding='utf-8')
    evidence={'status':'review_required','plan_sha256':expected,'video_sha256':sha(video),'frames':plan['frames'],'fps':fps,'samples':N,'sample_rate':SR,'cues':caps,'speech_background_rms':metrics,'mix_loudness':loudness(out/'mix.wav'),'asr_gate_pass':all(c['cer']<=.05 for c in caps),'caption_timing':'ASR estimated, rounded to frame grid','human_listening':False,'mix_sha256':sha(out/'mix.wav')}
    (out/'mix-report.json').write_text(json.dumps(evidence,ensure_ascii=False,indent=2));return evidence
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('plan',type=Path);p.add_argument('out',type=Path);p.add_argument('--expected',required=True);a=p.parse_args();plan=json.loads(a.plan.read_text());root=a.plan.resolve().parent;report=json.loads(confined(root,plan['asr_report']).read_text());print(json.dumps(mix(plan,report,root,a.out,a.expected),ensure_ascii=False,indent=2))
