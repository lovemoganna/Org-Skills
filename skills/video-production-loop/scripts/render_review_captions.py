"""Burn explicitly review-only reference captions without changing encoded audio."""
import hashlib, json, math, subprocess, tempfile, shutil, sys
from pathlib import Path

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def probe(p): return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(p)]))
def audio_hash(p): return subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-map','0:a:0','-c','copy','-f','hash','-hash','sha256','-']).decode().strip()
def validate(r, reference, duration):
    if r.get('status')!='review_only' or r.get('timestamp_kind')!='asr_estimated_word': raise ValueError('review-only estimates required')
    if not math.isfinite(duration) or duration<=0 or not r.get('cues'): raise ValueError('missing cues')
    end=0
    for c in r['cues']:
        a,b,t=c['start'],c['end'],c['text']
        if not all(isinstance(x,(int,float)) and math.isfinite(x) for x in (a,b)) or not end<=a<b<=duration+.05 or round(a*100)>=round(b*100): raise ValueError('invalid or overlapping cue')
        if not isinstance(t,str) or not 0<len(t)<=34 or any(x in t for x in ('\n','\r','{','}','\\')): raise ValueError('unsafe or long cue')
        end=b
    if ''.join(c['text'] for c in r['cues'])!=reference.replace('\n','').replace('\r',''): raise ValueError('reference mismatch')
def stamp(t):
    v=round(t*100); return f'{v//360000}:{v//6000%60:02d}:{v//100%60:02d}.{v%100:02d}'
def render(video,original,reference,review,output):
    video,original,reference,review,output=[Path(p).resolve() for p in (video,original,reference,review,output)]
    if output.exists(): raise FileExistsError(output)
    r=json.loads(review.read_text(encoding='utf8'))
    if any(sha(p)!=r[k] for p,k in [(video,'video_sha256'),(original,'audio_sha256'),(reference,'reference_sha256')]): raise ValueError('input hash mismatch')
    info=probe(video); v=next(s for s in info['streams'] if s['codec_type']=='video'); before=audio_hash(video)
    validate(r,reference.read_text(encoding='utf8'),float(info['format']['duration']))
    w,h=v['width'],v['height']; size=round(h*.042); margin=round(h*.057)
    header=f'''[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Noto Sans CJK SC,{size},&H00F8F8F2,&H00FFFFFF,&H10202220,&H80202220,0,0,0,0,100,100,0,0,3,8,0,2,60,60,{margin},1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    lines=[f'Dialogue: 0,{stamp(c["start"])},{stamp(c["end"])},Default,,0,0,0,,{c["text"]}' for c in r['cues']]
    with tempfile.TemporaryDirectory() as td:
        td=Path(td); (td/'captions.ass').write_text(header+'\n'.join(lines)+'\n',encoding='utf8'); tmp=td/'render.mp4'
        subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(video),'-vf','ass=captions.ass','-map','0:v:0','-map','0:a:0','-c:v','libx264','-preset','ultrafast','-threads','4','-crf','19','-c:a','copy','-movflags','+faststart',str(tmp)],cwd=td,check=True)
        subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(tmp),'-f','null','-'],check=True)
        av=next(s for s in probe(tmp)['streams'] if s['codec_type']=='video')
        if audio_hash(tmp)!=before or any(v.get(k)!=av.get(k) for k in ('width','height','nb_frames','r_frame_rate')): raise ValueError('media changed unexpectedly')
        with output.open('xb') as f, tmp.open('rb') as src: shutil.copyfileobj(src,f)
    return {'status':'review_only','cues':len(lines),'sha256':sha(output),'audio_packet_hash':before,'video_frames':av.get('nb_frames'),'cer':r.get('cer')}
if __name__=='__main__': print(json.dumps(render(*sys.argv[1:]),ensure_ascii=False))
