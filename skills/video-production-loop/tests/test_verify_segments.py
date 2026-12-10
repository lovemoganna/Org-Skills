"""Small real-media regression for segment gate; no product media or credentials."""
import copy, subprocess, tempfile, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from verify_segments import validate,digest
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    for name,n,color in [('a.mp4',2,'black'),('b.mp4',3,'white')]:
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',f'color=c={color}:s=64x48:r=24','-frames:v',str(n),'-c:v','libx264','-pix_fmt','yuv420p',str(root/name)],check=True)
    src,cfg='a'*64,'b'*64;profile={'width':64,'height':48,'fps':24,'frames':5}
    m={'schema':1,'source_sha256':src,'config_sha256':cfg,'profile':copy.deepcopy(profile),'chunks':[{'path':'a.mp4','start':0,'end_exclusive':2,'sha256':digest(root/'a.mp4')},{'path':'b.mp4','start':2,'end_exclusive':5,'sha256':digest(root/'b.mp4')}]}
    assert validate(m,root,src,cfg,profile)['total_frames']==5
    cases=[lambda q:q.update(source_sha256='0'*64),lambda q:q.update(config_sha256='0'*64),lambda q:q['chunks'].pop(),lambda q:q['chunks'][1].update(start=3),lambda q:q['chunks'][1].update(start=1),lambda q:q['chunks'][0].update(sha256='0'*64),lambda q:q['chunks'][0].update(path='../outside.mp4'),lambda q:q['profile'].update(fps=30),lambda q:(q['chunks'].pop(),q['profile'].update(frames=2)),lambda q:q['chunks'][1].update(path='a.mp4',sha256=q['chunks'][0]['sha256'])]
    for edit in cases:
        q=copy.deepcopy(m);edit(q)
        try:validate(q,root,src,cfg,profile)
        except ValueError:pass
        else:raise AssertionError('unexpected acceptance')
    print('11/11 segment-gate cases passed with real synthetic media')
