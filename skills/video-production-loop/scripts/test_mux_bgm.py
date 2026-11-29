"""Offline integration test using synthetic media; no private assets or network."""
import json, subprocess, sys, tempfile, unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name('mux_bgm.py')


def run(*args, check=True):
    return subprocess.run([str(x) for x in args], check=check, capture_output=True)


class MuxTest(unittest.TestCase):
    def test_offline_and_negative_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            video, music, silence, out = (d / n for n in ('v.mp4', 'm.wav', 's.wav', 'out.mp4'))
            run('ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=c=blue:s=320x180:r=24:d=5', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', video)
            run('ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'sine=frequency=440:sample_rate=44100:duration=6', music)
            run('ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-t', '6', silence)
            def mux(audio, output, *opts, source=video):
                return run(sys.executable, SCRIPT, source, audio, output, *opts, check=False)
            result = mux(music, out)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            def streams(file):
                return json.loads(run('ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-of', 'json', file).stdout)['streams']
            def frames(file):
                return run('ffmpeg', '-v', 'error', '-i', file, '-map', '0:v:0', '-f', 'hash', '-hash', 'sha256', '-').stdout
            v, a = streams(out)
            self.assertEqual((v['width'], v['height'], int(v['nb_read_frames'])), (320, 180, 120))
            self.assertAlmostEqual(float(a['duration']), 5, places=2)
            self.assertEqual(frames(video), frames(out))
            self.assertNotEqual(mux(silence, d/'silent.mp4').returncode, 0)
            self.assertFalse((d/'silent.mp4').exists())
            self.assertNotEqual(mux(music, d/'short.mp4', '--start', '2').returncode, 0)
            self.assertFalse((d/'short.mp4').exists())
            before = out.read_bytes()
            self.assertNotEqual(mux(music, out).returncode, 0)
            self.assertEqual(out.read_bytes(), before)
            # Existing audio must be replaced, not mixed; explicit zero fades are supported.
            replaced = d/'replaced.mp4'
            result = mux(music, replaced, '--fade-in', '0', '--fade-out', '0', source=out)
            self.assertEqual(result.returncode, 0, result.stderr.decode())
            self.assertEqual(len([s for s in streams(replaced) if s['codec_type'] == 'audio']), 1)
            self.assertEqual(frames(out), frames(replaced))


if __name__ == '__main__':
    unittest.main()
