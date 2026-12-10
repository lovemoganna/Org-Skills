import unittest
from PIL import Image
from fractions import Fraction
from composition import compose,crop_at,dependencies,validate_index
class Source:
    w=64;h=36;n=12;fps=12
    def __init__(self,c):self.c=c
    def frame(self,i):return Image.new('RGB',(self.w,self.h),self.c)
def shot(start,end,source):return dict(start=start,end=end,source=source,**{'in':0,'out':12},rate_num=1,rate_den=1,hold=True,crop_from=[0,0,64,36],crop_to=[8,4,48,27])
class Test(unittest.TestCase):
    def setUp(self):
        self.a=shot(0,12,'a');self.b=shot(8,20,'b');self.src={'a':Source('red'),'b':Source('blue')};self.idx=[dict(file='a.json',start=0,end=12),dict(file='b.json',start=8,end=20)]
    def test_start(self):self.assertEqual(compose(0,[self.a,self.b],self.src,(64,36),24)[0].getpixel((0,0)),(255,0,0))
    def test_end(self):self.assertEqual(compose(19,[self.a,self.b],self.src,(64,36),24)[0].getpixel((0,0)),(0,0,255))
    def test_overlap_endpoints(self):
        self.assertEqual(compose(8,[self.a,self.b],self.src,(64,36),24)[2],0);self.assertEqual(compose(11,[self.a,self.b],self.src,(64,36),24)[2],1)
    def test_overlap_inside(self):
        p,ids,u=compose(9,[self.a,self.b],self.src,(64,36),24);self.assertEqual(u,Fraction(7,27));self.assertEqual(ids,[4,0]);self.assertTrue(0<p.getpixel((0,0))[0]<255)
    def test_reverse(self):
        seq=[compose(f,[self.a,self.b],self.src,(64,36),24)[0].tobytes() for f in range(20)];self.assertEqual(seq,[compose(f,[self.a,self.b],self.src,(64,36),24)[0].tobytes() for f in reversed(range(20))][::-1])
    def test_black_transition(self):
        self.a['transition']='through_black'
        colors=[compose(f,[self.a,self.b],self.src,(64,36),24)[0].getpixel((0,0)) for f in range(8,12)]
        self.assertEqual(colors,[(255,0,0),(0,0,0),(0,0,0),(0,0,255)])
    def test_bad_transition(self):
        self.a['transition']='unknown'
        with self.assertRaises(ValueError):compose(9,[self.a,self.b],self.src,(64,36),24)
    def test_crop(self):self.assertEqual(crop_at(self.a,0,self.src['a'],(64,36)),(0,0,64,36));self.assertEqual(crop_at(self.a,11,self.src['a'],(64,36)),(8,4,56,31))
    def test_crop_invalid(self):
        self.a['crop_to']=[30,0,48,27]
        with self.assertRaises(ValueError):crop_at(self.a,3,self.src['a'],(64,36))
    def test_dependencies(self):
        validate_index(self.idx,20);self.assertEqual(dependencies(self.idx,0,8),{'a.json'});self.assertEqual(dependencies(self.idx,8,12),{'a.json','b.json'});self.assertEqual(dependencies(self.idx,12,20),{'b.json'})
    def test_invalid_index(self):
        self.idx[1]['start']=12
        with self.assertRaises(ValueError):validate_index(self.idx,20)
    def test_uncovered(self):
        with self.assertRaises(ValueError):compose(20,[self.a,self.b],self.src,(64,36),24)
    def test_exhausted(self):
        self.a.update({'out':1,'hold':False})
        with self.assertRaises(ValueError):compose(3,[self.a],self.src,(64,36),24)
if __name__=='__main__':unittest.main(verbosity=2)
