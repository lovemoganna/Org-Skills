"""Offline integration test using synthetic media; no private assets or network."""
import json, subprocess, sys, tempfile, unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name('mux_bgm.py')


def run(*args, check=True):
    return subprocess.run([str(x) for x in args], check=check, capture_output=True)


class MuxTest(unittest.TestCase):
    def test_matroska_without_stream_durations(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            video = directory / 'video.mkv'
            longer_audio = directory / 'longer-audio.mkv'
            delayed_video = directory / 'delayed-video.mkv'
            delayed_video_only = directory / 'delayed-video-only.mkv'
            music = directory / 'music.mka'
            delayed_music = directory / 'delayed-music.mkv'
            short_first_track = directory / 'short-first-track.mka'
            run('ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'color=c=blue:s=160x90:r=24:d=1',
                '-c:v', 'libx264', video)
            run('ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'sine=frequency=440:duration=3',
                '-c:a', 'pcm_s16le', music)
            run('ffmpeg', '-v', 'error', '-i', video, '-i', music,
                '-map', '0:v:0', '-map', '1:a:0', '-c', 'copy', longer_audio)
            run('ffmpeg', '-v', 'error', '-itsoffset', '0.5', '-i', video, '-i', music,
                '-map', '0:v:0', '-map', '1:a:0', '-c', 'copy', delayed_video)
            run('ffmpeg', '-v', 'error', '-itsoffset', '2', '-i', video,
                '-c', 'copy', delayed_video_only)
            run('ffmpeg', '-v', 'error', '-i', video, '-itsoffset', '0.5', '-i', music,
                '-map', '0:v:0', '-map', '1:a:0', '-c', 'copy', delayed_music)
            run('ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'sine=frequency=220:duration=0.5',
                '-i', music, '-map', '0:a:0', '-map', '1:a:0', '-c:a', 'pcm_s16le', short_first_track)

            cases = ((video, music, 'single-track'), (longer_audio, music, 'mixed-length'),
                     (delayed_video, music, 'delayed-video'),
                     (delayed_video_only, music, 'delayed-video-only'),
                     (video, delayed_music, 'delayed-music'))
            for source, bgm, name in cases:
                with self.subTest(source=source.name):
                    output = directory / f'{name}.mp4'
                    result = run(sys.executable, SCRIPT, source, bgm, output,
                                 '--fade-in', '0', '--fade-out', '0', check=False)
                    self.assertEqual(result.returncode, 0, result.stderr.decode())
                    report = json.loads(result.stdout)
                    self.assertAlmostEqual(report['videoSeconds'], 1, places=2)
                    self.assertTrue(report['videoPacketsUnchanged'])
                    self.assertTrue(report['fullDecode'])
                    audio_stream = json.loads(run('ffprobe', '-v', 'error', '-select_streams', 'a:0',
                                                  '-show_streams', '-of', 'json', output).stdout)['streams'][0]
                    self.assertAlmostEqual(float(audio_stream['duration']), 1, places=2)

            output = directory / 'short.mp4'
            result = run(sys.executable, SCRIPT, video, short_first_track, output,
                         '--fade-in', '0', '--fade-out', '0', check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b'BGM too short', result.stderr)
            self.assertFalse(output.exists())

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
