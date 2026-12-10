"""Actual encoded media fixture; declared synthetic timing, not an ASR result."""
import copy, hashlib, json, subprocess, tempfile, unittest
from pathlib import Path
from av_narrative import validate, objsha, sha
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);p=cls.root
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=black:s=64x48:r=24','-frames:v','48','-c:v','libx264','-pix_fmt','yuv420p',str(p/'v.mp4')],check=True)
        for i in (0,1):subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:sample_rate=48000:duration=0.3','-c:a','pcm_s16le',str(p/f'{i}.wav')],check=True)
        cls.report={'voice':'synthetic_test','cues':[{'id':i,'text':f'cue{i}','text_sha256':hashlib.sha256(f'cue{i}'.encode()).hexdigest(),'file':f'{i}.wav','sha256':sha(p/f'{i}.wav'),'duration':.3,'edit_distance':0,'reference_chars':4,'cer':0,'segments':[{'start':.02,'end':.25}]} for i in (0,1)]}
        (p/'asr.json').write_text(json.dumps(cls.report));cls.plan={'version':1,'fps':24,'frames':48,'video':'v.mp4','video_sha256':sha(p/'v.mp4'),'asr_report':'asr.json','asr_sha256':sha(p/'asr.json'),'voice':'synthetic_test','shots':[{'id':'a','kind':'shot','start':0,'end':21},{'id':'t','kind':'transition','start':21,'end':27},{'id':'b','kind':'shot','start':27,'end':48}],'cues':[{'id':i,'text':f'cue{i}','audio':f'{i}.wav','sha256':cls.report['cues'][i]['sha256'],'shot':'ab'[i],'start_frame':2 if i==0 else 28} for i in (0,1)]}
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def check(self,p=None,r=None,expected=None):
        p=self.plan if p is None else p;r=self.report if r is None else r;return validate(p,r,self.root,expected or objsha(p))
    def change(self,fn):
        p=copy.deepcopy(self.plan);fn(p)
        with self.assertRaises(ValueError):self.check(p)
    def test_valid(self):
        _,rows=self.check();self.assertEqual(len(rows),2);self.assertEqual(rows[0][3],4000);self.assertEqual(rows[0][4],18400)
    def test_plan_digest(self):
        with self.assertRaises(ValueError):self.check(expected='a'*64)
    def test_video_digest(self):self.change(lambda p:p.update(video_sha256='a'*64))
    def test_video_profile(self):self.change(lambda p:p.update(frames=49))
    def test_asr_digest(self):self.change(lambda p:p.update(asr_sha256='a'*64))
    def test_voice(self):self.change(lambda p:p.update(voice='other'))
    def test_gap(self):self.change(lambda p:p['shots'][1].update(start=22))
    def test_transition(self):self.change(lambda p:p['cues'][0].update(shot='t',start_frame=21))
    def test_cross_boundary(self):self.change(lambda p:p['cues'][0].update(start_frame=17))
    def test_text(self):self.change(lambda p:p['cues'][0].update(text='other'))
    def test_audio_digest(self):self.change(lambda p:p['cues'][0].update(sha256='a'*64))
    def test_path(self):self.change(lambda p:p['cues'][0].update(audio='../0.wav'))
    def test_duplicate(self):self.change(lambda p:p['cues'][1].update(id=0))
    def test_missing_cue(self):self.change(lambda p:p['cues'].pop())
if __name__=='__main__':unittest.main(verbosity=2)
