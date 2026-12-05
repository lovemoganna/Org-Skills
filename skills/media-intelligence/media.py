"""Media Intelligence: local file operations and explicitly enabled URL retrieval."""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

HOSTS = {'youtube.com', 'www.youtube.com', 'youtu.be', 'www.bilibili.com', 'b23.tv', 'x.com', 'twitter.com', 'www.instagram.com'}
MAX_BYTES = 250 * 1024 * 1024
FORMATS = 'mov,matroska,webm,mp3,wav,ogg,flac,mpegts,aac'


def run(args, timeout=120):
    if not shutil.which(args[0]):
        raise RuntimeError(f'Missing dependency: {args[0]}')
    p = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, text=True, timeout=timeout, check=True)
    return p.stdout


def probe(path):
    return json.loads(run(['ffprobe', '-v', 'error', '-protocol_whitelist', 'file,pipe', '-format_whitelist', FORMATS,
                           '-show_format', '-show_streams', '-of', 'json', str(path)]))


def local(root, name):
    p = (root / name).resolve(strict=True)
    if not p.is_relative_to(root) or not p.is_file() or p.stat().st_size > MAX_BYTES:
        raise ValueError('Invalid input path or file size')
    return p


_TIMESTAMP = r'(?:[0-9]{2,}:)?[0-5][0-9]:[0-5][0-9]\.[0-9]{3}'
_CUE = re.compile(rf'^({_TIMESTAMP})[ \t]+-->[ \t]+({_TIMESTAMP})(?:[ \t]+.*)?
    root = Path(root).resolve(strict=True)
    if mode not in {'audio', 'clip', 'download', 'subtitles'}:
        raise ValueError('Unsupported mode')
    if mode in {'audio', 'clip'}:
        src = local(root, source)
        duration = float(probe(src)['format']['duration'])
        if not math.isfinite(duration) or duration <= 0 or duration > 7200:
            raise ValueError('Invalid or excessive duration')
        if mode == 'clip' and (start is None or end is None or not all(map(math.isfinite, (start, end))) or not 0 <= start < end <= duration):
            raise ValueError('Invalid clip interval')
    else:
        u = urlsplit(source)
        if u.scheme != 'https' or u.hostname not in HOSTS or u.username or u.password or u.port not in (None, 443):
            raise ValueError('Unsupported URL')
        if os.environ.get('MEDIA_NETWORK_ISOLATED') != '1':
            raise RuntimeError('Network mode disabled: isolated egress host required')
    out = Path(tempfile.mkdtemp(prefix='media-', dir=root))
    try:
        if mode == 'audio':
            run(['ffmpeg', '-nostdin', '-v', 'error', '-protocol_whitelist', 'file,pipe', '-format_whitelist', FORMATS, '-i', str(src), '-vn', '-c:a', 'libmp3lame', '-fs', str(MAX_BYTES), str(out / 'audio.mp3')])
        elif mode == 'clip':
            run(['ffmpeg', '-nostdin', '-v', 'error', '-protocol_whitelist', 'file,pipe', '-format_whitelist', FORMATS, '-i', str(src), '-ss', str(start), '-t', str(end-start), '-c:v', 'libx264', '-c:a', 'aac', '-fs', str(MAX_BYTES), str(out / 'clip.mp4')])
        else:
            args = ['yt-dlp', '--ignore-config', '--no-plugin-dirs', '--no-playlist', '--no-exec', '--no-cache-dir', '--restrict-filenames', '--socket-timeout', '15', '--retries', '1', '--max-filesize', '250M', '-o', str(out / '%(id)s.%(ext)s')]
            if mode == 'subtitles':
                args += ['--skip-download', '--write-subs', '--write-auto-subs', '--sub-langs', 'en.*,zh.*', '--sub-format', 'vtt']
            else:
                args += ['-f', 'bv*+ba/b', '--merge-output-format', 'mp4']
            run(args + ['--', source], timeout=300)
        files = sorted(out.iterdir())
        if not files or any(not p.is_file() or p.is_symlink() or p.stat().st_size == 0 for p in files) or sum(p.stat().st_size for p in files) > MAX_BYTES:
            raise RuntimeError('Missing or invalid output')
        if mode == 'download' and (len(files) != 1 or files[0].suffix.lower() in {'.part', '.tmp', '.ytdl'}):
            raise RuntimeError('Expected one finalized video artifact')
        result = []
        for p in files:
            info = {'path': str(p.relative_to(root)), 'bytes': p.stat().st_size}
            if mode == 'subtitles':
                if not valid_vtt(p):
                    raise RuntimeError('No valid timed subtitle')
            else:
                meta = probe(p)
                d = float(meta['format']['duration'])
                types = {s['codec_type'] for s in meta['streams']}
                if not math.isfinite(d) or d <= 0 or not types.intersection({'audio', 'video'}):
                    raise RuntimeError('Invalid media')
                if mode == 'download' and not any(s['codec_type'] == 'video' and not s.get('disposition', {}).get('attached_pic') for s in meta['streams']):
                    raise RuntimeError('Downloaded artifact has no video stream')
                if mode == 'audio' and (types != {'audio'} or abs(d-duration) > 0.5):
                    raise RuntimeError('Audio verification failed')
                if mode == 'clip' and ('video' not in types or abs(d-(end-start)) > 0.5):
                    raise RuntimeError('Clip verification failed')
                info.update(duration=d, streams=sorted(types))
            result.append(info)
        return {'status': 'verified', 'mode': mode, 'artifacts': result}
    except BaseException:
        shutil.rmtree(out, ignore_errors=True)
        raise


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--root', required=True)
    p.add_argument('mode', choices=['audio', 'clip', 'download', 'subtitles'])
    p.add_argument('source')
    p.add_argument('--start', type=float)
    p.add_argument('--end', type=float)
    a = p.parse_args()
    print(json.dumps(process(a.root, a.mode, a.source, a.start, a.end), ensure_ascii=False))


if __name__ == '__main__':
    main()
)


def timestamp_seconds(value):
    fields = value.split(':')
    return sum(float(field) * 60**i for i, field in enumerate(reversed(fields)))


def valid_vtt(path):
    if path.suffix != '.vtt':
        return False
    content = path.read_text(encoding='utf-8-sig').replace('\r\n', '\n').replace('\r', '\n')
    blocks = re.split(r'\n[ \t]*\n+', content.strip('\n'))
    if not re.fullmatch(r'WEBVTT(?:[ \t][^\n]*)?', blocks[0].split('\n')[0]):
        return False
    count = 0
    for block in blocks[1:]:
        lines = block.splitlines()
        if not lines or re.fullmatch(r'NOTE(?:[ \t].*)?|STYLE|REGION', lines[0]):
            continue
        index = 0 if '-->' in lines[0] else 1
        if index >= len(lines):
            return False
        cue = _CUE.fullmatch(lines[index])
        if not cue or timestamp_seconds(cue[1]) >= timestamp_seconds(cue[2]) or not any(line.strip() for line in lines[index+1:]):
            return False
        count += 1
    return count > 0


def process(root, mode, source, start=None, end=None):
    root = Path(root).resolve(strict=True)
    if mode not in {'audio', 'clip', 'download', 'subtitles'}:
        raise ValueError('Unsupported mode')
    if mode in {'audio', 'clip'}:
        src = local(root, source)
        duration = float(probe(src)['format']['duration'])
        if not math.isfinite(duration) or duration <= 0 or duration > 7200:
            raise ValueError('Invalid or excessive duration')
        if mode == 'clip' and (start is None or end is None or not all(map(math.isfinite, (start, end))) or not 0 <= start < end <= duration):
            raise ValueError('Invalid clip interval')
    else:
        u = urlsplit(source)
        if u.scheme != 'https' or u.hostname not in HOSTS or u.username or u.password or u.port not in (None, 443):
            raise ValueError('Unsupported URL')
        if os.environ.get('MEDIA_NETWORK_ISOLATED') != '1':
            raise RuntimeError('Network mode disabled: isolated egress host required')
    out = Path(tempfile.mkdtemp(prefix='media-', dir=root))
    try:
        if mode == 'audio':
            run(['ffmpeg', '-nostdin', '-v', 'error', '-protocol_whitelist', 'file,pipe', '-format_whitelist', FORMATS, '-i', str(src), '-vn', '-c:a', 'libmp3lame', '-fs', str(MAX_BYTES), str(out / 'audio.mp3')])
        elif mode == 'clip':
            run(['ffmpeg', '-nostdin', '-v', 'error', '-protocol_whitelist', 'file,pipe', '-format_whitelist', FORMATS, '-i', str(src), '-ss', str(start), '-t', str(end-start), '-c:v', 'libx264', '-c:a', 'aac', '-fs', str(MAX_BYTES), str(out / 'clip.mp4')])
        else:
            args = ['yt-dlp', '--ignore-config', '--no-plugin-dirs', '--no-playlist', '--no-exec', '--no-cache-dir', '--restrict-filenames', '--socket-timeout', '15', '--retries', '1', '--max-filesize', '250M', '-o', str(out / '%(id)s.%(ext)s')]
            if mode == 'subtitles':
                args += ['--skip-download', '--write-subs', '--write-auto-subs', '--sub-langs', 'en.*,zh.*', '--sub-format', 'vtt']
            else:
                args += ['-f', 'bv*+ba/b', '--merge-output-format', 'mp4']
            run(args + ['--', source], timeout=300)
        files = sorted(out.iterdir())
        if not files or any(not p.is_file() or p.is_symlink() or p.stat().st_size == 0 for p in files) or sum(p.stat().st_size for p in files) > MAX_BYTES:
            raise RuntimeError('Missing or invalid output')
        result = []
        for p in files:
            info = {'path': str(p.relative_to(root)), 'bytes': p.stat().st_size}
            if mode == 'subtitles':
                if p.suffix != '.vtt' or not p.read_text(encoding='utf-8').lstrip('\ufeff').startswith('WEBVTT') or '-->' not in p.read_text(encoding='utf-8'):
                    raise RuntimeError('No valid timed subtitle')
            else:
                meta = probe(p)
                d = float(meta['format']['duration'])
                types = {s['codec_type'] for s in meta['streams']}
                if not math.isfinite(d) or d <= 0 or not types.intersection({'audio', 'video'}):
                    raise RuntimeError('Invalid media')
                if mode == 'audio' and (types != {'audio'} or abs(d-duration) > 0.5):
                    raise RuntimeError('Audio verification failed')
                if mode == 'clip' and ('video' not in types or abs(d-(end-start)) > 0.5):
                    raise RuntimeError('Clip verification failed')
                info.update(duration=d, streams=sorted(types))
            result.append(info)
        return {'status': 'verified', 'mode': mode, 'artifacts': result}
    except BaseException:
        shutil.rmtree(out, ignore_errors=True)
        raise


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--root', required=True)
    p.add_argument('mode', choices=['audio', 'clip', 'download', 'subtitles'])
    p.add_argument('source')
    p.add_argument('--start', type=float)
    p.add_argument('--end', type=float)
    a = p.parse_args()
    print(json.dumps(process(a.root, a.mode, a.source, a.start, a.end), ensure_ascii=False))


if __name__ == '__main__':
    main()
