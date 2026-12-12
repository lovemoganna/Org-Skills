#!/usr/bin/env python3
"""Offline structural check of a delivered series ZIP; not visual or runtime acceptance."""
import argparse
import hashlib
import json
import struct
import zipfile
from html.parser import HTMLParser


class Reader(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = []
        self.row = None
        self.caption = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'figure':
            if self.row is not None:
                raise ValueError('nested figure')
            self.row = {'id': attrs.get('data-scene'), 'images': [], 'captions': []}
        elif tag == 'img' and self.row is not None:
            self.row['images'].append(attrs.get('src'))
        elif tag == 'figcaption' and self.row is not None:
            self.row['captions'].append('')
            self.caption = True

    def handle_data(self, data):
        if self.caption and self.row is not None:
            self.row['captions'][-1] += data

    def handle_endtag(self, tag):
        if tag == 'figcaption':
            self.caption = False
        elif tag == 'figure' and self.row is not None:
            self.rows.append(self.row)
            self.row = None


def verify(z, expected_count):
    """Expected count comes from the caller's frozen request, not the package itself."""
    errors = []
    def require(ok, reason):
        if not ok:
            errors.append(reason)
    try:
        names = z.namelist()
        require(len(names) == len(set(names)), 'duplicate archive member')
        m = json.loads(z.read('manifest.json'))
        scenes = m['scenes']
        require(isinstance(scenes, list) and len(scenes) == expected_count, 'manifest count')
        require(m.get('expected_count') == expected_count, 'request count mismatch')
        require(isinstance(m.get('title'), str) and bool(m['title'].strip()), 'missing title')
        require(m.get('fictional') is True, 'missing fictional mark')
        raw_html = z.read('index.html').decode('utf-8')
        parser = Reader()
        parser.feed(raw_html)
        parser.close()
        require(parser.row is None, 'unclosed figure')
        require(len(parser.rows) == expected_count, 'visible figure count')
        require('虚构' in raw_html, 'fictional mark absent from HTML')
        hashes, paths = set(), set()
        for i, scene in enumerate(scenes, 1):
            sid = f'{i:02d}'
            require(scene.get('id') == sid, f'{sid}: manifest order/id')
            caption = scene.get('caption')
            require(isinstance(caption, str) and bool(caption.strip()), f'{sid}: missing caption')
            path = scene.get('image')
            require(path == f'images/{sid}.png' and path not in paths, f'{sid}: image path/duplicate')
            paths.add(path)
            data = z.read(path)
            digest = hashlib.sha256(data).hexdigest()
            require(digest == scene.get('sha256'), f'{sid}: image hash mismatch')
            require(digest not in hashes, f'{sid}: duplicate image bytes')
            hashes.add(digest)
            require(data[:16] == b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR', f'{sid}: invalid PNG header')
            w, h = struct.unpack('>II', data[16:24])
            require(w > 0 and h > 0 and w * 5 == h * 4, f'{sid}: ratio is not exact 4:5')
            require(scene.get('dimensions') == [w, h], f'{sid}: dimensions mismatch')
            if i <= len(parser.rows):
                row = parser.rows[i-1]
                require(row['id'] == sid, f'{sid}: visible order/id')
                require(row['images'] == [path], f'{sid}: visible image binding')
                require(row['captions'] == [caption], f'{sid}: visible caption binding')
        require(len(hashes) == expected_count, 'unique image count')
        require({n for n in names if n.startswith('images/') and n.endswith('.png')} == paths, 'unexpected image members')
    except (KeyError, ValueError, TypeError, OSError, struct.error, zipfile.BadZipFile) as exc:
        errors.append(f'invalid package: {exc}')
    return errors


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive')
    p.add_argument('--expected-count', type=int, required=True)
    a = p.parse_args()
    if a.expected_count <= 0:
        p.error('expected count must be positive')
    try:
        with zipfile.ZipFile(a.archive) as z:
            errors = verify(z, a.expected_count)
    except (OSError, zipfile.BadZipFile) as exc:
        errors = [str(exc)]
    print(json.dumps({'structural_pass': not errors, 'errors': errors,
                      'scope': 'package count, exact ratio, byte uniqueness, ordered image/caption binding; not visual or runtime acceptance'}, ensure_ascii=False))
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
