import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from media import process, run, probe


class MediaTest(unittest.TestCase):
    def test_local_and_gates(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            run(['ffmpeg', '-nostdin', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=size=160x120:rate=25', '-f', 'lavfi', '-i', 'sine=frequency=440', '-t', '4', '-c:v', 'libx264', '-c:a', 'aac', str(root / 'sample.mp4')])
            for mode, args, expected in [('audio', (), 4), ('clip', (1, 3), 2)]:
                r = process(root, mode, 'sample.mp4', *args)
                self.assertEqual(r['status'], 'verified')
                p = root / r['artifacts'][0]['path']
                meta = probe(p)
                self.assertAlmostEqual(float(meta['format']['duration']), expected, delta=0.5)
                print(mode, p.name, p.stat().st_size, meta['format']['duration'])
            with self.assertRaises(ValueError):
                process(root, 'clip', 'sample.mp4', 3, 1)
            with self.assertRaises((ValueError, FileNotFoundError)):
                process(root, 'audio', '../outside.mp4')
            with self.assertRaises(ValueError):
                process(root, 'download', 'https://127.0.0.1/')
            with patch.dict('os.environ', {'MEDIA_NETWORK_ISOLATED': '0'}):
                with self.assertRaises(RuntimeError):
                    process(root, 'download', 'https://www.youtube.com/watch?v=test')
            before = set(root.iterdir())
            with patch.dict('os.environ', {'MEDIA_NETWORK_ISOLATED': '1'}), patch('media.run', side_effect=RuntimeError('simulated network failure')):
                with self.assertRaises(RuntimeError):
                    process(root, 'download', 'https://www.youtube.com/watch?v=test')
            self.assertEqual(before, set(root.iterdir()))


if __name__ == '__main__':
    unittest.main()
