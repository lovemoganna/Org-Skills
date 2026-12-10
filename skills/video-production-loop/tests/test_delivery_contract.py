"""Real FFmpeg regression for optional strict delivery mode; no external assets."""
import hashlib,json,struct,subprocess,sys,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
SCRIPTS=HERE.parent/'scripts' if (HERE.parent/'scripts'/'verify_media.py').is_file() else HERE
sys.path.insert(0,str(SCRIPTS))
from delivery_contract import digest,streamhash

def ff(*args):
    subprocess.run(['ffmpeg','-v','error','-nostdin','-threads','1',*map(str,args)],check=True,capture_output=True)

def make_vfr(source,target):
    # Test fixture only: change two sample durations in a simple tail-moov MP4,
    # preserving count, total duration and encoded picture bytes.
    data=bytearray(source.read_bytes());u32=lambda i:struct.unpack_from('>I',data,i)[0]
    def find(start,end,name):
        while start+8<=end:
            size=u32(start)
            if not 8<=size<=end-start:raise ValueError('unexpected atom size')
            if data[start+4:start+8]==name:return start,size
            start+=size
        raise ValueError('missing atom '+str(name))
    start,end=0,len(data);parents=[]
    for name in (b'moov',b'trak',b'mdia',b'minf',b'stbl',b'stts'):
        offset,size=find(start,end,name);parents.append((offset,size));start,end=offset+8,offset+size
    if parents[0][0]+parents[0][1]!=len(data):raise ValueError('fixture requires tail moov')
    off,size=parents[-1];count,delta=u32(off+16),u32(off+20)
    if size!=24 or u32(off+12)!=1 or count!=48 or delta%2:raise ValueError('unexpected fixture timing table')
    replacement=struct.pack('>I4s8I',40,b'stts',0,3,1,delta+delta//2,1,delta-delta//2,46,delta)
    data[off:off+size]=replacement
    for i,n in parents[:-1]:struct.pack_into('>I',data,i,n+16)
    target.write_bytes(data)

class StrictDelivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);r=cls.root
        ff('-f','lavfi','-i','testsrc2=s=160x90:r=24:d=2','-an','-c:v','libx264','-threads','1','-pix_fmt','yuv420p',r/'silent.mp4')
        ff('-i',r/'silent.mp4','-f','lavfi','-i','sine=frequency=440:sample_rate=48000:duration=2','-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac',r/'full.mp4')
        ff('-i',r/'silent.mp4','-f','lavfi','-i','sine=frequency=440:sample_rate=48000:duration=0.25','-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac',r/'short.mp4')
        ff('-i',r/'full.mp4','-map','0:v:0','-map','0:a:0','-map','0:a:0','-c','copy',r/'double.mp4')
        ff('-i',r/'full.mp4','-map','0:v:0','-map','0:v:0','-map','0:a:0','-c','copy',r/'double_video.mp4')
        ff('-i',r/'silent.mp4','-itsoffset','0.5','-f','lavfi','-i','sine=frequency=440:sample_rate=48000:duration=1.5','-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac',r/'delayed.mp4')
        ff('-f','lavfi','-i','testsrc2=s=160x90:r=24:d=2','-an','-c:v','libx264','-bf','0','-threads','1','-pix_fmt','yuv420p','-use_editlist','0',r/'vfr-base.mp4')
        make_vfr(r/'vfr-base.mp4',r/'vfr.mp4')
        cls.spec={'width':160,'height':90,'fps':24,'scenes':[{'seconds':1},{'seconds':1}]}
        (r/'spec.json').write_text(json.dumps(cls.spec));cls.counter=0
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def verify(self,video='full.mp4',mode='narration',edit=None,trust=None,strict=True,audio=None,spec=None,output=None):
        r=self.root;type(self).counter+=1;i=self.counter
        c={'schema':1,'width':160,'height':90,'fps':24,'frames':48,'audio_mode':mode}
        if edit:edit(c)
        cp=r/f'contract-{i}.json';cp.write_text(json.dumps(c));sp=r/f'spec-{i}.json';sp.write_text(json.dumps(spec or self.spec));out=output or r/f'out-{i}'
        cmd=[sys.executable,str(SCRIPTS/'verify_media.py'),'--video',str(r/video),'--spec',str(sp),'--out',str(out),'--audio',audio or ('forbidden' if mode=='silent' else 'required')]
        if strict:cmd+=['--delivery-contract',str(cp),'--expected-contract-sha256',trust or digest(cp)]
        result=subprocess.run(cmd,capture_output=True,text=True)
        report=json.loads((out/'media-report.json').read_text()) if (out/'media-report.json').exists() else None
        return result,report
    def accept(self,**kwargs):
        p,r=self.verify(**kwargs);self.assertEqual(p.returncode,0,p.stderr+str(r));self.assertTrue(r['passed']);return r
    def reject(self,message,**kwargs):
        p,r=self.verify(**kwargs);self.assertNotEqual(p.returncode,0);self.assertFalse(r['passed']);self.assertIn(message,r['error'])
    def test_full(self):self.assertTrue(self.accept()['checks']['strictDeliveryContract'])
    def test_silent(self):self.accept(video='silent.mp4',mode='silent')
    def test_bgm(self):self.accept(mode='bgm-only')
    def test_legacy_short_false_positive(self):self.accept(video='short.mp4',strict=False)
    def test_short(self):self.reject('audio stream does not cover',video='short.mp4')
    def test_legacy_double_false_positive(self):self.accept(video='double.mp4',strict=False)
    def test_double(self):self.reject('unexpected stream inventory',video='double.mp4')
    def test_double_video(self):self.reject('unexpected stream inventory',video='double_video.mp4')
    def test_delayed(self):self.reject('audio stream does not cover',video='delayed.mp4')
    def test_vfr(self):self.reject('nonuniform',video='vfr.mp4',mode='silent')
    def test_legacy_vfr_false_positive(self):self.accept(video='vfr.mp4',mode='silent',strict=False)
    def test_wrong_digest(self):self.reject('untrusted delivery contract',trust='0'*64)
    def test_wrong_duration(self):self.reject('spec differs',edit=lambda c:c.update(frames=24))
    def test_wrong_audio_policy(self):self.reject('audio policy differs',audio='optional')
    def test_silent_with_audio(self):self.reject('unexpected stream inventory',mode='silent')
    def test_packets(self):self.accept(edit=lambda c:c.update(video_packet_sha256=streamhash(self.root/'full.mp4','0:v:0'),audio_packet_sha256=streamhash(self.root/'full.mp4','0:a:0')))
    def test_wrong_packet(self):self.reject('audio_packet_sha256 differs',edit=lambda c:c.update(audio_packet_sha256='0'*64))
    def test_old_report_not_overwritten(self):
        out=self.root/'protected';out.mkdir();p=out/'media-report.json';p.write_text('{"old":true}')
        result,_=self.verify(output=out);self.assertNotEqual(result.returncode,0);self.assertEqual(p.read_text(),'{"old":true}')
if __name__=='__main__':unittest.main(verbosity=2)
