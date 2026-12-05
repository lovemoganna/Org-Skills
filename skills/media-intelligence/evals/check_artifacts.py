"""External deterministic outcome grader. Mock only the unavailable network transport;
real files and FFprobe are used. This does not certify online downloading."""
import importlib.util, os, subprocess, sys, tempfile, unittest, shutil, json
from pathlib import Path
from unittest.mock import patch

candidate = Path(sys.argv.pop(1)).resolve()
spec = importlib.util.spec_from_file_location('target_media', candidate / 'media.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

def cmd(*args):
    return subprocess.check_output(args, stderr=subprocess.PIPE, text=True)

class Outcome(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(); cls.root = Path(cls.tmp.name)
        cmd('ffmpeg','-nostdin','-v','error','-f','lavfi','-i','testsrc2=size=160x120:rate=25','-f','lavfi','-i','sine=frequency=440','-t','4','-c:v','libx264','-c:a','aac',str(cls.root/'sample.mp4'))
        cmd('ffmpeg','-nostdin','-v','error','-f','lavfi','-i','sine=frequency=440','-t','4',str(cls.root/'audio.mp3'))
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def mock_transport(self, mode, artifacts, reject=False):
        original = m.run
        def fake(args, timeout=120):
            if args[0] != 'yt-dlp': return original(args, timeout)
            out = Path(args[args.index('-o')+1]).parent
            for name, data in artifacts.items():
                dest = out/name
                if isinstance(data, Path): shutil.copyfile(data, dest)
                else: dest.write_text(data, encoding='utf-8')
            return ''
        prior = set(self.root.iterdir())
        with patch.dict(os.environ, {'MEDIA_NETWORK_ISOLATED':'1'}), patch.object(m,'run',side_effect=fake):
            if reject:
                with self.assertRaises((RuntimeError, ValueError)):
                    m.process(self.root, mode, 'https://www.youtube.com/watch?v=test')
                self.assertEqual(set(self.root.iterdir()),prior)
            else:
                r=m.process(self.root, mode, 'https://www.youtube.com/watch?v=test')
                self.assertEqual(r['status'],'verified')
                self.assertEqual(len(r['artifacts']),len(artifacts))
                return r
    def test_failure_invalid_vtt(self):
        self.mock_transport('subtitles',{'bad.vtt':'WEBVTT\n\nnot a timestamp --> nonsense\nFake text\n'},reject=True)
    def test_failure_reversed_vtt(self):
        self.mock_transport('subtitles',{'bad.vtt':'WEBVTT\n\n00:00:03.000 --> 00:00:01.000\nFake text\n'},reject=True)
    def test_failure_audio_only_download(self):
        self.mock_transport('download',{'audio.mp3':self.root/'audio.mp3'},reject=True)
    def test_failure_partial_download(self):
        self.mock_transport('download',{'video.mp4.part':self.root/'sample.mp4'},reject=True)
    def test_generalization_mixed_outputs(self):
        self.mock_transport('download',{'video.mp4':self.root/'sample.mp4','second.mp4':self.root/'sample.mp4'},reject=True)
    def test_generalization_empty_caption(self):
        self.mock_transport('subtitles',{'bad.vtt':'WEBVTT\n\n00:00:01.000 --> 00:00:02.000\n\n'},reject=True)
    def test_regression_good_video(self):
        r=self.mock_transport('download',{'video.mp4':self.root/'sample.mp4'})
        p=self.root/r['artifacts'][0]['path']; data=json.loads(cmd('ffprobe','-v','error','-show_streams','-of','json',str(p)))
        self.assertEqual({s['codec_type'] for s in data['streams']},{'video','audio'})
    def test_regression_good_vtt(self):
        r=self.mock_transport('subtitles',{'en.vtt':'\ufeffWEBVTT\n\nNOTE sample\n\ncue-1\n00:01.000 --> 00:02.000 align:start\nHello\n\n00:00:02.000 --> 00:00:03.000\nWorld\n'})
        self.assertIn('Hello',(self.root/r['artifacts'][0]['path']).read_text())
    def test_regression_local(self):
        for mode,args,expected,streams in [('audio',(),4,{'audio'}),('clip',(1,3),2,{'audio','video'})]:
            r=m.process(self.root,mode,'sample.mp4',*args); p=self.root/r['artifacts'][0]['path']
            data=json.loads(cmd('ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)))
            self.assertAlmostEqual(float(data['format']['duration']),expected,delta=0.5)
            self.assertEqual({s['codec_type'] for s in data['streams']},streams)
    def test_regression_no_network(self):
        with patch.dict(os.environ, {'MEDIA_NETWORK_ISOLATED':'0'}):
            with self.assertRaises(RuntimeError): m.process(self.root,'download','https://www.youtube.com/watch?v=test')

unittest.main(verbosity=2)
