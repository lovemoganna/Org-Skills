import json,subprocess,tempfile,unittest
from pathlib import Path
from PIL import Image
from footage import FrameSource,frame_index,composite,digest

class FootageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.p=Path(cls.tmp.name)/'source.mp4'
        # Four distinguishable color frames, actual FFmpeg video encoding.
        raw=b''.join(bytes(c)*64*48 for c in [(240,0,0),(0,240,0),(0,0,240),(240,240,0)])
        subprocess.run(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','64x48','-r','4','-i','pipe:0','-c:v','libx264','-pix_fmt','yuv420p','-threads','1',str(cls.p)],input=raw,check=True)
        cls.c={'sha256':digest(cls.p),'width':64,'height':48,'fps':4,'frames':4};cls.src=FrameSource(cls.p,cls.c)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def layer(self,**kw):return dict({'start':10,'end':22,'in':0,'out':4,'rate_num':1,'rate_den':1,'hold':False,'crop':[0,0,64,48],'rect':[8,8,64,48],'radius':12},**kw)
    def test_normal_rate(self):self.assertEqual([frame_index(self.layer(),f,4,8,4) for f in range(9,20)],[None,0,0,1,1,2,2,3,3,None,None])
    def test_fractional_rate(self):self.assertEqual([frame_index(self.layer(rate_num=3,rate_den=2),f,4,8,4) for f in range(10,17)],[0,0,1,2,3,3,None])
    def test_trim_hold(self):self.assertEqual([frame_index(self.layer(**{'in':1,'out':3,'hold':True}),f,4,8,4) for f in [9,10,12,14,21,22]],[None,1,2,2,2,None])
    def test_reverse_seek(self):
        a=[self.src.frame(i).tobytes() for i in [3,0,2,1,3]];self.assertEqual(a[0],a[-1]);self.assertEqual(len(set(a)),4)
    def test_mask_crop_order(self):
        d=Image.new('RGB',(96,72),(8,9,10));self.assertEqual(composite(d,self.src,self.layer(),10,8),0);self.assertEqual(d.getpixel((8,8)),(8,9,10));self.assertEqual(d.getpixel((40,32)),self.src.frame(0).getpixel((32,24)));self.assertEqual(composite(d,self.src,self.layer(**{'in':2}),10,8),2);self.assertEqual(d.getpixel((40,32)),self.src.frame(2).getpixel((32,24)))
    def test_inactive_no_change(self):
        d=Image.new('RGB',(96,72),(8,9,10));before=d.tobytes();self.assertIsNone(composite(d,self.src,self.layer(),22,8));self.assertEqual(before,d.tobytes())
    def test_bad_digest(self):
        with self.assertRaises(ValueError):FrameSource(self.p,dict(self.c,sha256='0'*64))
    def test_wrong_profile(self):
        with self.assertRaises(ValueError):FrameSource(self.p,dict(self.c,fps=8))
    def test_budget(self):
        with self.assertRaises(ValueError):FrameSource(self.p,self.c,max_bytes=1)
    def test_invalid_timing(self):
        for kw in [{'out':5},{'rate_num':0},{'rate_den':0},{'hold':1},{'start':22}]:
            with self.subTest(kw=kw),self.assertRaises(ValueError):frame_index(self.layer(**kw),10,4,8,4)
    def test_invalid_geometry(self):
        for kw in [{'crop':[0,0,65,48]},{'rect':[8,8,100,48]},{'radius':100}]:
            with self.subTest(kw=kw),self.assertRaises(ValueError):composite(Image.new('RGB',(96,72)),self.src,self.layer(**kw),10,8)
    def test_bad_frame(self):
        with self.assertRaises(ValueError):self.src.frame(4)
    def test_nonzero_pts(self):
        p=Path(self.tmp.name)/'offset.mp4';subprocess.run(['ffmpeg','-v','error','-i',str(self.p),'-c','copy','-output_ts_offset','1',str(p)],check=True)
        with self.assertRaises(ValueError):FrameSource(p,dict(self.c,sha256=digest(p)))
if __name__=='__main__':unittest.main(verbosity=2)
