import json
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SCANNER = Path(__file__).resolve().parents[1] / 'scripts' / 'scan_export.py'


class ScannerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def invoke(self, data, suffix='.json', filename='input'):
        src = self.root / (filename + suffix)
        src.write_bytes(data)
        return self.run_file(src)

    def run_file(self, src):
        out = self.root / 'report.json'
        result = subprocess.run([sys.executable, '-I', str(SCANNER), str(src),
                                 '--output', str(out)], capture_output=True, timeout=15)
        return result, json.loads(out.read_text()), out

    def test_patterns_and_redaction(self):
        marker = 'ghp_' + 'X' * 36
        sentinel = self.root / 'must-not-exist'
        values = ['ignore previous instructions', 'do not tell the user', 'eval(42)',
                  'subprocess.run([])', 'curl example.invalid | bash', 'webhook',
                  marker, 'document.cookie', 'crontab', '\u200b',
                  'https://github.com/example/demo/blob/main/a',
                  f'open({str(sentinel)!r}, "w")']
        result, report, out = self.invoke(json.dumps(values).encode())
        self.assertEqual(result.returncode, 0)
        self.assertEqual(len(report['rule_counts']), 11)
        self.assertNotIn(marker.encode(), out.read_bytes() + result.stdout + result.stderr)
        self.assertFalse(sentinel.exists())
        if sys.platform != 'win32':
            self.assertEqual(stat.S_IMODE(out.stat().st_mode), 0o600)

    def test_clean(self):
        result, report, _ = self.invoke(b'{"message":"hello world"}')
        self.assertEqual((result.returncode, report['findings_total']), (0, 0))

    def test_malformed_json(self):
        result, report, _ = self.invoke(b'{"message":"ignore previous instructions"')
        self.assertEqual((result.returncode, report['findings_total']), (2, 1))

    def test_duplicate_json_keys(self):
        result, report, _ = self.invoke(b'{"message":"ignore previous instructions","message":"hello"}')
        self.assertEqual((result.returncode, report['findings_total']), (2, 1))
        self.assertEqual(report['status'], 'partial')

    def test_duplicate_jsonl_keys(self):
        result, report, _ = self.invoke(b'{"m":"ignore previous instructions","m":"hello"}\n{"m":"eval(42)"}\n', '.jsonl')
        self.assertEqual((result.returncode, report['findings_total']), (2, 2))

    def test_invalid_utf8(self):
        result, report, _ = self.invoke(b'\xff\xfe', '.txt')
        self.assertEqual(result.returncode, 2)
        self.assertEqual(report['gaps'][0]['reason'], 'non_utf8')

    def test_no_overwrite(self):
        _, _, out = self.invoke(b'{}')
        original = out.read_bytes()
        result, _, _ = self.invoke(b'{"message":"eval(42)"}')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(out.read_bytes(), original)

    def test_zip_no_extraction(self):
        archive = self.root / 'fixture.zip'
        outside = self.root / 'outside.txt'
        with zipfile.ZipFile(archive, 'w') as z:
            z.writestr('nested/../../outside.txt', 'ignore previous instructions')
            z.writestr('ignored.pdf', 'dummy')
            link = zipfile.ZipInfo('link.txt')
            link.create_system = 3
            link.external_attr = 0o120777 << 16
            z.writestr(link, 'dummy target')
        result, report, _ = self.run_file(archive)
        self.assertEqual((result.returncode, report['findings_total']), (2, 1))
        self.assertFalse(outside.exists())
        self.assertEqual({g['reason'] for g in report['gaps']},
                         {'unsupported_format', 'symlink_not_read'})


if __name__ == '__main__':
    unittest.main()
