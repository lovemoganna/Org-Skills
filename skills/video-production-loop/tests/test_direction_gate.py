"""Pure contract regression: no aesthetic or actual-motion claim."""
import copy,json,unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from direction_gate import inspect

def fixture():
    p={'version':1,'kind':'promo','mode':'motion_led','frames':120,'min_substantive_share':.7}
    d={'version':1,'kind':'promo','mode':'motion_led','frames':120,'concept':'continuous_world','opening':'input','ending':'output','style':{'palette_reason':'theme','type_reason':'readability','motion_signature':'signal'},'beats':[{'start':i,'end':i+40,'action':'tracking','shot':'wide','transition':'continuous','subject':'signal','intent':'follow signal','movement_reason':'reveal destination'} for i in range(0,120,40)]}
    return p,d
class Gate(unittest.TestCase):
    def test_valid_not_delivery(self):
        p,d=fixture();r=inspect(d,p);self.assertEqual(r['status'],'review_required');self.assertFalse(r['delivery_verified']);self.assertEqual(r['substantive_planned_frame_share'],1)
    def test_kind_mismatch(self):
        p,d=fixture();d['kind']='explainer';self.assertEqual(inspect(d,p)['status'],'blocked')
    def test_mode_downgrade(self):
        p,d=fixture();d['mode']='static_allowed';self.assertEqual(inspect(d,p)['status'],'blocked')
    def test_duration_downgrade(self):
        p,d=fixture();d['frames']=80;d['beats'].pop();self.assertEqual(inspect(d,p)['status'],'blocked')
    def test_gap(self):
        p,d=fixture();d['beats'][1]['start']=41;self.assertEqual(inspect(d,p)['status'],'blocked')
    def test_overlap(self):
        p,d=fixture();d['beats'][1]['start']=39;self.assertEqual(inspect(d,p)['status'],'blocked')
    def test_missing_style(self):
        p,d=fixture();del d['style']['motion_signature'];self.assertEqual(inspect(d,p)['status'],'blocked')
    def test_unknown_action(self):
        p,d=fixture();d['beats'][0]['action']='magic';self.assertEqual(inspect(d,p)['status'],'blocked')
    def test_zero_threshold(self):
        p,d=fixture();p['min_substantive_share']=0;self.assertEqual(inspect(d,p)['status'],'blocked')
    def test_decorative_majority(self):
        p,d=fixture();d['beats'][0]['action']='decorative';self.assertEqual(inspect(d,p)['status'],'blocked')
    def test_static_exception(self):
        p,d=fixture();p['kind']=d['kind']='documentary';p['mode']=d['mode']='static_allowed';p['min_substantive_share']=0
        for b in d['beats']:b['action']='still';b['transition']='cut'
        self.assertEqual(inspect(d,p)['status'],'review_required')
    def test_repeated_structure_warning(self):
        p,d=fixture();prior=copy.deepcopy(d);d['style']['palette_reason']='new color';r=inspect(d,p,prior);self.assertEqual(r['status'],'review_required');self.assertTrue(any('fingerprint' in x for x in r['warnings']))
    def test_repeated_fade_warning(self):
        p,d=fixture();d['beats'][1]['transition']=d['beats'][2]['transition']='fade';r=inspect(d,p);self.assertEqual(r['status'],'review_required');self.assertTrue(any('page/fade' in x for x in r['warnings']))
    def test_no_motion(self):
        p,d=fixture()
        for b in d['beats']:b['action']='page_swap'
        self.assertEqual(inspect(d,p)['status'],'blocked')
if __name__=='__main__':unittest.main(verbosity=2)
