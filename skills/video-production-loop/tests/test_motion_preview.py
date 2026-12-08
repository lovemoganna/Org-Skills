"""Standalone regression for the optional offline preview renderer."""
import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import ImageFont

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from render_motion_preview import Renderer, validate, render

class MotionTest(unittest.TestCase):
    def setUp(self):
        self.spec=json.loads((ROOT/"assets/motion-preview-fixture.json").read_text(encoding="utf8"))

    def test_invalid(self):
        for name in ("kind","source","beat","negative"):
            s=copy.deepcopy(self.spec)
            if name=="kind":s["scenes"][0]["kind"]="unknown"
            if name=="source":del s["scenes"][1]["source"]
            if name=="beat":s["scenes"][0]["beats"][0]=100
            if name=="negative":s["scenes"][1]["values"][0]=-1
            with self.subTest(name=name), self.assertRaises((KeyError,ValueError)):
                validate(s)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg required")
    def test_real_render(self):
        # ASCII fixture permits a known local font; Chinese font visual review is separate.
        import os
        font=os.environ.get("MOTION_TEST_FONT")
        self.assertTrue(font and Path(font).is_file(),"set MOTION_TEST_FONT to a local font")
        r=Renderer(self.spec,font)
        for q in self.spec["scenes"]:
            self.assertNotEqual(r.frame(q,0,0).crop((44,120,916,445)).tobytes(),r.frame(q,q["frames"]-1,0).crop((44,120,916,445)).tobytes())
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"fixture.mp4"
            render(self.spec,font,out)
            result=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-show_streams","-of","json",str(out)]))
            self.assertEqual(len(result["streams"]),1)
            v=result["streams"][0]
            self.assertEqual((v["width"],v["height"],int(v["nb_read_frames"])),(960,540,96))
            with self.assertRaises(FileExistsError):render(self.spec,font,out)

if __name__=="__main__":
    unittest.main()
