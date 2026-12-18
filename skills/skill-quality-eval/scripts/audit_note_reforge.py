#!/usr/bin/env python3
"""Read-only audit of note-reforge eval source hashes and public label exposure.
Run from a checkout: python audit_note_reforge.py --root /path/to/Org-Skills
Exit 0: structural/integrity checks pass; 1: findings; 2: unreadable/invalid input.
This does not establish behavioral performance or genuine test secrecy.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import tempfile

LABELS = {'KEEP', 'PATCH', 'REFORGE', 'BLOCK'}
MANIFEST = 'skills/note-reforge/evals/evals.json'


def classify_source(raw, expected):
    actual = hashlib.sha256(raw).hexdigest()
    if actual == expected:
        return actual, 'EXACT'
    # Diagnose only uniform LF or CRLF text; do not normalize mixed/standalone CR.
    if b'\x00' not in raw and b'\n' in raw:
        try:
            raw.decode('utf-8')
        except UnicodeDecodeError:
            return actual, 'MISMATCH'
        if b'\r' not in raw:
            alternate = raw.replace(b'\n', b'\r\n')
        elif not re.search(br'(?<!\r)\n|\r(?!\n)', raw):
            alternate = raw.replace(b'\r\n', b'\n')
        else:
            alternate = None
        if alternate is not None and hashlib.sha256(alternate).hexdigest() == expected:
            return actual, 'LINE_ENDING_ONLY'
    return actual, 'MISMATCH'


def audit(root, data):
    root = Path(root).resolve()
    cases = data['evals']
    if not isinstance(cases, list) or not cases:
        raise ValueError('evals must be a nonempty list')
    counts, held, ids, paths = Counter(), Counter(), set(), set()
    findings, hashes = [], []
    exposed = 0
    for c in cases:
        cid, label = c['case_id'], c['expected_decision']
        if not isinstance(cid, str) or not cid or label not in LABELS:
            raise ValueError('invalid case ID or decision')
        if type(c['is_held_out']) is not bool:
            raise ValueError('invalid held-out flag')
        if cid in ids:
            findings.append(f'duplicate case ID: {cid}')
        ids.add(cid)
        counts[label] += 1
        if c['is_held_out']:
            held[label] += 1
        files = c['files']
        if not isinstance(files, list) or len(files) != 1:
            raise ValueError('expected one source file per case')
        rel = Path(files[0])
        path = (root / rel).resolve()
        if rel.is_absolute() or not path.is_relative_to(root):
            raise ValueError('source path outside checkout')
        if path in paths:
            findings.append(f'duplicate source path: {cid}')
        paths.add(path)
        expected = c['source_sha256']
        if not isinstance(expected, str) or not re.fullmatch('[0-9a-f]{64}', expected):
            raise ValueError('invalid source_sha256')
        actual, classification = classify_source(path.read_bytes(), expected)
        hashes.append({'case_id': cid, 'expected': expected, 'actual': actual, 'match': actual == expected,
                       'classification': classification})
        if actual != expected:
            findings.append(f'source hash mismatch: {cid} ({classification})')
        tokens = re.split(r'[^A-Za-z]+', f'{cid} {rel.name}'.upper())
        if label in tokens:
            exposed += 1
    if data['total_cases'] != len(cases) or data['distribution'] != dict(counts) or data['held_out_count'] != sum(held.values()):
        findings.append('declared counts disagree with actual cases')
    missing = sorted(LABELS - set(held))
    if missing:
        findings.append('held-out decisions absent: ' + ', '.join(missing))
    if exposed:
        findings.append(f'expected decision appears in case ID/source basename: {exposed}')
    return {'cases': len(cases), 'counts': dict(counts), 'held_out': dict(held), 'label_exposure': exposed,
            'hash_matches': sum(x['match'] for x in hashes),
            'line_ending_only': sum(x['classification'] == 'LINE_ENDING_ONLY' for x in hashes),
            'hashes': hashes, 'findings': findings,
            'scope': 'integrity and obvious label exposure only; not a blind or behavioral evaluation'}


def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        cases = []
        for i, label in enumerate(sorted(LABELS)):
            p = root / f'{i}.org'
            b = f'fixture {i}\n'.encode()
            p.write_bytes(b)
            cases.append({'case_id': f'case_{i}', 'expected_decision': label, 'is_held_out': True,
                          'files': [p.name], 'source_sha256': hashlib.sha256(b).hexdigest()})
        d = {'evals': cases, 'total_cases': 4, 'distribution': dict.fromkeys(LABELS, 1), 'held_out_count': 4}
        assert not audit(root, d)['findings']
        p.write_bytes(b'changed')
        assert audit(root, d)['hash_matches'] == 3
        p.write_bytes(b)
        cases[0]['case_id'] = 'case_' + cases[0]['expected_decision']
        assert audit(root, d)['label_exposure'] == 1
        cases[0]['is_held_out'] = False
        assert any('held-out decisions absent' in s for s in audit(root, d)['findings'])
        assert any('declared counts' in s for s in audit(root, d)['findings'])
        cases[0]['files'] = ['../escape.org']
        try:
            audit(root, d)
        except ValueError:
            pass
        else:
            raise AssertionError('outside checkout accepted')
    print('PASS: clean, byte drift, label exposure, missing coverage, count mismatch, path escape (6 checks)')
    lf = '原始\n样本\n'.encode()
    crlf = lf.replace(b'\n', b'\r\n')
    h = lambda b: hashlib.sha256(b).hexdigest()
    for raw, expected, classification in [
        (lf, h(lf), 'EXACT'), (crlf, h(crlf), 'EXACT'),
        (lf, h(crlf), 'LINE_ENDING_ONLY'), (crlf, h(lf), 'LINE_ENDING_ONLY'),
        (lf + b'changed', h(crlf), 'MISMATCH'),
        (b'a\r\nb\n', h(b'a\r\nb\r\n'), 'MISMATCH'),
        (b'a\rb\n', h(b'a\rb\r\n'), 'MISMATCH'),
        (b'a\x00\n', h(b'a\x00\r\n'), 'MISMATCH'),
        (b'\xff\n', h(b'\xff\r\n'), 'MISMATCH'),
        (b'abc', h(b'abcd'), 'MISMATCH'),
        (b'a\n', h(b'a\r\n\r\n'), 'MISMATCH'),
    ]:
        actual, reason = classify_source(raw, expected)
        assert reason == classification
        assert actual == h(raw)
        assert (actual == expected) == (reason == 'EXACT')
    # Regression: line-ending diagnosis must not pass the byte-integrity gate.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / 'sample.org').write_bytes(lf)
        case = {'case_id': 'sample', 'expected_decision': 'KEEP',
                'is_held_out': True, 'files': ['sample.org'], 'source_sha256': h(crlf)}
        report = audit(root, {'evals': [case], 'total_cases': 1,
                              'distribution': {'KEEP': 1}, 'held_out_count': 1})
        assert report['hash_matches'] == 0 and report['line_ending_only'] == 1
        assert any('source hash mismatch' in f for f in report['findings'])
    print('PASS: 11 line-ending classification cases and strict audit gate')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path.cwd())
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        try:
            report = audit(args.root, json.loads((args.root / MANIFEST).read_text(encoding='utf-8')))
        except (OSError, ValueError, TypeError, KeyError) as exc:
            print(json.dumps({'error': str(exc)}, ensure_ascii=False))
            raise SystemExit(2)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        raise SystemExit(1 if report['findings'] else 0)
