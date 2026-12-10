"""Finalize the fixed Legion study, not a generic renderer. Python stdlib + FFmpeg."""
import argparse, hashlib, json, subprocess, tempfile
from pathlib import Path
FPS=24; FRAMES=1383; DURATION=FRAMES/FPS
AUDIO_SHA='adf59825cb47e38178a23f6a60cf4af727ef499da46f0af70d47466cdd962c22'
def run(*a): return subprocess.check_output(a)
def digest(p): return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def probe(p): return json.loads(run('ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)))
def streams(p,typ): return [s for s in probe(p)['streams'] if s['codec_type']==typ]
def packet_hash(p,typ): return run('ffmpeg','-v','error','-i',str(p),'-map',f'0:{typ}:0','-c','copy','-f','streamhash','-hash','sha256','-').decode().strip().split('=')[-1]
def require(ok,msg):
    if not ok: raise ValueError(msg)
def validate_video(p, silent):
    d=probe(p); v=[s for s in d['streams'] if s['codec_type']=='video']; a=[s for s in d['streams'] if s['codec_type']=='audio']
    require(len(v)==1 and len(a)==(0 if silent else 1) and len(d['streams'])==(1 if silent else 2),'unexpected streams')
    v=v[0]; require((v['width'],v['height'],v['r_frame_rate'],int(v['nb_frames']))==(1920,1080,'24/1',FRAMES),'video profile mismatch')
    require(abs(float(v['duration'])-DURATION)<.001,'video duration mismatch')
    return d

def finalize(video,audio,out,expected_visual_sha256):
    out=Path(out); video=Path(video); audio=Path(audio); report=out.with_suffix('.json')
    require(not out.exists() and not report.exists(),'output or report exists')
    require(isinstance(expected_visual_sha256,str) and len(expected_visual_sha256)==64 and all(c in '0123456789abcdef' for c in expected_visual_sha256),'invalid expected visual digest')
    require(digest(video)==expected_visual_sha256,'visual track SHA mismatch')
    require(digest(audio)==AUDIO_SHA,'original narration SHA mismatch')
    validate_video(video,True)
    a=streams(audio,'audio');require(len(a)==1 and abs(float(probe(audio)['format']['duration'])-DURATION)<1/FPS,'audio profile mismatch')
    out.parent.mkdir(parents=True,exist_ok=True)
    before=packet_hash(video,'v')
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        tmp=Path(tmp); aa=tmp/'audio.m4a'; target=tmp/'final.mp4'
        run('ffmpeg','-v','error','-i',str(audio),'-map','0:a:0','-c:a','aac','-b:a','128k',str(aa))
        run('ffmpeg','-v','error','-i',str(video),'-i',str(aa),'-map','0:v:0','-map','1:a:0','-c','copy','-movflags','+faststart',str(target))
        d=validate_video(target,False); av=streams(target,'audio')[0]
        require(abs(float(av['duration'])-DURATION)<1/FPS,'muxed audio duration mismatch')
        require(packet_hash(target,'v')==before,'video packet hash changed')
        require(packet_hash(target,'a')==packet_hash(aa,'a'),'audio packet hash changed on mux')
        run('ffmpeg','-v','error','-xerror','-i',str(target),'-f','null','-')
        evidence={'source_video_sha256':digest(video),'expected_visual_sha256':expected_visual_sha256,'source_audio_sha256':digest(audio),'video_packet_sha256':before,'aac_packet_sha256':packet_hash(target,'a'),'final_sha256':digest(target),'full_decode':True,'video_frames':FRAMES,'duration':DURATION,'audio_duration':float(av['duration']),'audio_reencoded_once_to_aac':True,'speech_review_only':True,'historical_cer':.05263157894736842,'probe':d}
        # exclusive creation prevents accidental replacement even if a concurrent producer appears
        with out.open('xb') as f:
            with target.open('rb') as g:
                import shutil; shutil.copyfileobj(g,f)
        with report.open('x') as f: json.dump(evidence,f,indent=2)
    return evidence
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('video');p.add_argument('audio');p.add_argument('output');p.add_argument('--expected-visual-sha256',required=True);a=p.parse_args();e=finalize(a.video,a.audio,a.output,a.expected_visual_sha256);print(json.dumps({k:v for k,v in e.items() if k!='probe'},indent=2))
