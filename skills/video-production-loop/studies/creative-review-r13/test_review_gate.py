import unittest,copy,tempfile,json,hashlib
from pathlib import Path
from review_gate import validate_manifest,assess,digest
class ReviewGateTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);d=Path(self.tmp.name);(d/'media').mkdir();tokens=['a'*12,'b'*12,'c'*12];self.tokens=tokens
        for t,v in zip(tokens,[b'fixture A',b'fixture B',b'fixture A']):(d/'media'/f'{t}.mp4').write_bytes(v)
        media={t:{'file':f'media/{t}.mp4','sha256':digest(d/'media'/f'{t}.mp4'),'frames':24,'duration':1,'audio_sha256':'f'*64} for t in tokens}
        self.m={'schema':1,'session':'fixture','media':media,'pairs':[{'id':'p','tokens':tokens[:2],'duration':1,'audio':True,'axes':['legibility']},{'id':'q','tokens':[tokens[0],tokens[2]],'duration':1,'audio':True,'axes':['legibility']}]};self.path=d/'manifest.json';self.path.write_text(json.dumps(self.m));self.expected=digest(self.path);self.r={'schema':1,'manifest_sha256':self.expected,'session':'fixture','origin':'synthetic_test','reviewer_id':'test','device':'fixture','pairs':[{'id':p['id'],'order':list(reversed(p['tokens'])),'watched_both':True,'heard_both':True,'axes':{'legibility':'tie'},'overall':'tie','time_seconds':None,'note':''} for p in self.m['pairs']]}
    def check(self,r=None):return assess(self.m,self.expected,self.r if r is None else r)
    def reject(self,edit):
        r=copy.deepcopy(self.r);edit(r)
        with self.assertRaises(ValueError):self.check(r)
    def test_tie(self):self.assertFalse(self.check()['delivery_verified']);self.assertEqual(self.check()['human_self_report_count'],0)
    def test_reversed(self):self.r['pairs'][0].update(overall='A',time_seconds=.5,note='fixture');self.assertEqual(self.check()['results'][0]['overall'],self.tokens[1])
    def test_control(self):self.r['pairs'][1].update(overall='B',time_seconds=.5,note='fixture');self.assertEqual(len(self.check()['flags']),1)
    def test_abstain(self):self.r['pairs'][0].update(overall='uncertain',axes={'legibility':'uncertain'},watched_both=False,heard_both=False);self.assertTrue(self.check()['flags'])
    def test_human_not_authorized(self):self.r['origin']='human_self_report';self.assertIsNone(self.check()['independent_human_count']);self.assertFalse(self.check()['delivery_verified'])
    def test_bad_binding(self):self.reject(lambda r:r.update(manifest_sha256='0'*64))
    def test_missing_pair(self):self.reject(lambda r:r['pairs'].pop())
    def test_duplicate_pair(self):self.reject(lambda r:r['pairs'].append(r['pairs'][0]))
    def test_bad_order(self):self.reject(lambda r:r['pairs'][0].update(order=['a'*12,'c'*12]))
    def test_unseen(self):self.reject(lambda r:r['pairs'][0].update(watched_both=False))
    def test_unheard(self):self.reject(lambda r:r['pairs'][0].update(heard_both=False))
    def test_invalid_axis(self):self.reject(lambda r:r['pairs'][0].update(axes={}))
    def test_missing_evidence(self):self.reject(lambda r:r['pairs'][0].update(overall='A'))
    def test_out_of_range(self):self.reject(lambda r:r['pairs'][0].update(overall='A',time_seconds=1,note='fixture'))
    def test_bad_origin(self):self.reject(lambda r:r.update(origin='independent_human_verified'))
    def test_manifest_bytes(self):self.assertEqual(validate_manifest(self.path,self.expected),self.m);self.path.write_text('{}');self.assertRaises(ValueError,validate_manifest,self.path,self.expected)
    def test_media_bytes(self):(self.path.parent/'media'/('a'*12+'.mp4')).write_bytes(b'tampered');self.assertRaises(ValueError,validate_manifest,self.path,self.expected)
    def test_audio_mismatch(self):self.m['media']['b'*12]['audio_sha256']='e'*64;self.path.write_text(json.dumps(self.m));self.assertRaises(ValueError,validate_manifest,self.path,digest(self.path))
if __name__=='__main__':unittest.main(verbosity=2)
