"""Deterministic regression for camera and review-caption contracts."""
import copy, json, math, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from PIL import Image, ImageDraw
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from render_motion_preview import Renderer, camera_box, local_asset, render
from render_review_captions import validate, render as caption_render, sha, probe

class MotionV4(unittest.TestCase):
    def test_camera_bounds(self):
        for w,h in [(1600,530),(100,1200),(1200,100)]:
            for z in (1,1.6):
                for f in ([0,0],[1,1],[.5,.5]):
                    x,y,X,Y=camera_box(w,h,832/275,z,f)
                    self.assertTrue(-1e-9<=x<X<=w+1e-9 and -1e-9<=y<Y<=h+1e-9)
        for z,f in [(2,[.5,.5]),(1,[math.nan,.5])]:
            with self.assertRaises(ValueError):camera_box(1600,530,3,z,f)
    def test_paths(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); root=p/'assets';root.mkdir(); (p/'outside').write_text('private'); (root/'link').symlink_to(p/'outside')
            for name in ('../outside',str(p/'outside'),'link','missing.png'):
                with self.assertRaises(ValueError):local_asset(root,name)
    def test_cues(self):
        r={'status':'review_only','timestamp_kind':'asr_estimated_word','cues':[{'start':0,'end':.8,'text':'原文。'},{'start':1,'end':1.7,'text':'第二句。'}]}
        validate(r,'原文。\n第二句。',2)
        for edit in (lambda q:q.update(status='verified'),lambda q:q['cues'][1].update(start=.2),lambda q:q['cues'][1].update(end=3),lambda q:q['cues'][0].update(text='错误'),lambda q:q['cues'][0].update(text='{tag}')):
            q=copy.deepcopy(r);edit(q)
            with self.assertRaises(ValueError):validate(q,'原文。\n第二句。',2)
    def test_real_hd_camera(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); im=Image.new('RGB',(1200,400),'#253040');d=ImageDraw.Draw(im);d.rectangle((30,20,300,350),fill='#f0a030');d.ellipse((800,100,1000,300),fill='#55dcee');im.save(p/'asset.png')
            q={'kind':'image','title':'图像运镜','caption':'合成测试素材','source':'原创测试图','asset':'asset.png','items':['全景','焦点'],'beats':[0,.5],'frames':24,'camera':[{'zoom':1,'focus':[.5,.5]},{'zoom':1.6,'focus':[.8,.5]}]}
            s={'theme':'midnight','fps':24,'scale':2,'scenes':[q]};font=os.environ['MOTION_TEST_FONT']; r=Renderer(s,font,p)
            self.assertNotEqual(r.frame(q,0,0).crop((128,264,1792,814)).tobytes(),r.frame(q,23,0).crop((128,264,1792,814)).tobytes())
            out=p/'camera.mp4';render(s,font,out,asset_root=p)
            v=next(x for x in probe(out)['streams'] if x['codec_type']=='video')
            self.assertEqual((v['width'],v['height'],v['nb_frames']),(1920,1080,'24'))
    def test_real_caption_mux(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);video=p/'base.mp4'; original=p/'tone.wav';ref=p/'ref.txt';review=p/'review.json';out=p/'review.mp4'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:duration=2','-c:a','pcm_s16le',str(original)],check=True)
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=black:s=960x540:r=24:d=2','-i',str(original),'-c:v','libx264','-threads','2','-c:a','aac',str(video)],check=True)
            ref.write_text('字幕合成测试。',encoding='utf8');review.write_text(json.dumps({'status':'review_only','timestamp_kind':'asr_estimated_word','video_sha256':sha(video),'audio_sha256':sha(original),'reference_sha256':sha(ref),'cues':[{'start':.2,'end':1.6,'text':'字幕合成测试。'}]},ensure_ascii=False),encoding='utf8')
            result=caption_render(video,original,ref,review,out);self.assertEqual(result['video_frames'],'48');self.assertEqual(result['status'],'review_only')
            with self.assertRaises(FileExistsError):caption_render(video,original,ref,review,out)
            ref.write_text('被改写',encoding='utf8')
            with self.assertRaises(ValueError):caption_render(video,original,ref,review,p/'bad.mp4')
if __name__=='__main__':unittest.main()
