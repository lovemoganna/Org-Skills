"""Finalize an independently locked R12-style study. Retains silent picture master packets."""
import argparse,json,math,subprocess
from pathlib import Path
from av_narrative import need,sha,objsha,run,confined,decode,loudness,SR

def streamhash(p,kind):return run('ffmpeg','-v','error','-i',str(p),'-map',f'0:{kind}:0','-c','copy','-f','streamhash','-hash','sha256','-').decode().strip()
def profile(p,n,fps,w,h):
    d=json.loads(run('ffprobe','-v','error','-show_streams','-of','json',str(p)))['streams'];need(len(d)==2 and [x['codec_type'] for x in d]==['video','audio'],'unexpected output streams');v,a=d
    need((v['width'],v['height'],int(v['nb_frames']),v['r_frame_rate'])==(w,h,n,f'{fps}/1'),'output profile mismatch');need(abs(float(v['duration'])-n/fps)<.001 and abs(float(a['duration'])-n/fps)<.001,'duration mismatch');run('ffmpeg','-v','error','-xerror','-i',str(p),'-f','null','-')
def ass_text(cues,fps):
    def ts(f):
        c=round(f*100/fps);return f'{c//360000}:{c//6000%60:02}:{c//100%60:02}.{c%100:02}'
    h='''[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,Noto Sans CJK SC,58,&H00FFFFFF,&H00FFFFFF,&H00141A22,&H80141A22,0,0,0,0,100,100,1,0,1,3,1,2,120,120,160,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    for c in cues:
        text=c['text'];need(len(text)<=24 and not any(x in text for x in ['{','}','\\','\n','\r']),'unsupported fixed subtitle text')
        h+=f"Dialogue: 0,{ts(c['caption_start_frame'])},{ts(c['caption_end_frame'])},Caption,,0,0,0,,{{\\pos(960,880)}}{text}\n"
    return h

def finalize(plan_path,mix_dir,out,expected_plan,expected_mix_report):
    plan_path=Path(plan_path).resolve();root=plan_path.parent;mix_dir=Path(mix_dir).resolve();out=Path(out).resolve();plan=json.loads(plan_path.read_text());need(objsha(plan)==expected_plan,'trusted plan mismatch')
    rp=mix_dir/'mix-report.json';need(sha(rp)==expected_mix_report,'trusted mix report mismatch');r=json.loads(rp.read_text());need(r['plan_sha256']==expected_plan and r['video_sha256']==plan['video_sha256'],'mix plan mismatch')
    vid=confined(root,plan['video']);wav=mix_dir/'mix.wav';need(sha(vid)==plan['video_sha256'] and sha(wav)==r['mix_sha256'],'source bytes mismatch')
    n,fps=plan['frames'],plan['fps'];need(n==240 and fps==24,'fixed study finalizer profile');need(len(decode(wav))==n*SR//fps,'mix sample count')
    shots={s['id']:s for s in plan['shots']};need(len(r['cues'])==len(plan['cues']),'caption count');last=0
    for c,p in zip(r['cues'],plan['cues']):
        a,b=c['caption_start_frame'],c['caption_end_frame'];s=shots[p['shot']];need(c['id']==p['id'] and c['text']==p['text'] and c['shot']==p['shot'] and last<=a<b and s['start']<=a<b<=s['end'],'caption timing or text mismatch');last=b
    ass=ass_text(r['cues'],fps);out.mkdir(parents=True,exist_ok=False);(out/'captions.ass').write_text(ass,encoding='utf-8')
    master=out/'master.mp4';cap=out/'captioned.mp4';
    run('ffmpeg','-v','error','-xerror','-i',str(vid),'-i',str(wav),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','128k','-movflags','+faststart',str(master))
    profile(master,n,fps,1920,1080);need(streamhash(vid,'v')==streamhash(master,'v'),'visual packet change')
    level=loudness(master);need(-25<=level['input_i']<=-21 and level['input_tp']<=-1,'encoded study loudness gate')
    x,y=decode(wav),decode(master);k=min(len(x),len(y));corr=sum(a*b for a,b in zip(x[:k],y[:k]))/math.sqrt(sum(a*a for a in x[:k])*sum(b*b for b in y[:k]));need(corr>.99,'encoded mix correlation')
    # Run with cwd containing the fixed generated filename: no external ASS path injection.
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(master),'-vf','ass=captions.ass','-map','0:v:0','-map','0:a:0','-c:v','libx264','-threads','4','-preset','fast','-crf','17','-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart',str(cap)],cwd=out,check=True,timeout=90)
    profile(cap,n,fps,1920,1080);need(streamhash(cap,'a')==streamhash(master,'a'),'caption version audio packet change')
    e={'status':'review_required','plan_sha256':expected_plan,'mix_report_sha256':expected_mix_report,'master_sha256':sha(master),'captioned_sha256':sha(cap),'master_video_packet_hash':streamhash(master,'v'),'captioned_audio_packet_hash':streamhash(cap,'a'),'frames':n,'duration':n/fps,'decoded_mix_correlation':corr,'decoded_loudness':level,'study_loudness_target_lufs':[-25,-21],'asr_screen_pass':r['asr_gate_pass'],'human_listening':False,'full_decode':True,'caption_timing':'ASR estimated; fixed 1920x1080 style, centisecond rounding','captioned_video_reencoded':True}
    (out/'verification.json').write_text(json.dumps(e,ensure_ascii=False,indent=2));return e
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('plan');p.add_argument('mix_dir');p.add_argument('out');p.add_argument('--expected-plan',required=True);p.add_argument('--expected-mix-report',required=True);a=p.parse_args();print(json.dumps(finalize(a.plan,a.mix_dir,a.out,a.expected_plan,a.expected_mix_report),ensure_ascii=False,indent=2))
