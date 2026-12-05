"""Replace a video's audio with a local, authorized BGM; preserve video packets."""
import argparse, array, json, math, subprocess, sys, tempfile
from pathlib import Path


def run(*args):
    return subprocess.run(args, check=True, capture_output=True).stdout


def probe(path):
    return json.loads(run('ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)))


def finite_seconds(value):
    try:
        seconds = float(value)
    except (TypeError, ValueError):
        return None
    return seconds if math.isfinite(seconds) else None


def stream_timing(path, stream_type):
    metadata = probe(path)
    streams = metadata['streams']
    stream = next((item for item in streams if item['codec_type'] == stream_type), None)
    if stream is None:
        raise ValueError(f'{path}: no {stream_type} stream')

    container = metadata.get('format', {})
    stream_start = finite_seconds(stream.get('start_time'))
    container_start = finite_seconds(container.get('start_time'))
    offset = max(0.0, stream_start - container_start) if stream_start is not None and container_start is not None else 0.0
    seconds = finite_seconds(stream.get('duration'))
    if seconds is not None and seconds > 0:
        return seconds, offset

    # Whole-file duration may include another track or an initial gap.
    if len(streams) == 1 and stream_start == container_start == 0:
        seconds = finite_seconds(container.get('duration'))
        if seconds is not None and seconds > 0:
            return seconds, offset

    packets = json.loads(run('ffprobe', '-v', 'error', '-select_streams', str(stream['index']),
                             '-show_packets', '-show_entries', 'packet=pts_time,duration_time',
                             '-of', 'json', str(path))).get('packets', [])
    first_pts = last_pts = last_end = None
    for packet in packets:
        pts = finite_seconds(packet.get('pts_time'))
        if pts is None:
            continue
        first_pts = pts if first_pts is None else min(first_pts, pts)
        last_pts = pts if last_pts is None else max(last_pts, pts)
        duration = finite_seconds(packet.get('duration_time'))
        if duration is not None and duration > 0:
            end = pts + duration
            last_end = end if last_end is None else max(last_end, end)
    if first_pts is not None and last_end is not None and last_end > last_pts:
        if stream_start is None and container_start is not None:
            offset = max(0.0, first_pts - container_start)
        return last_end - first_pts, offset
    raise ValueError(f'{path}: cannot determine {stream_type} duration')


def video_hash(path):
    return run('ffmpeg', '-v', 'error', '-i', str(path), '-map', '0:v:0', '-c', 'copy', '-f', 'hash', '-hash', 'sha256', '-').decode().strip()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('video', type=Path)
    p.add_argument('bgm', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--start', type=float, default=0)
    p.add_argument('--gain-db', type=float, default=-3)
    p.add_argument('--fade-in', type=float, default=1.2)
    p.add_argument('--fade-out', type=float, default=2.5)
    a = p.parse_args()
    if not all(map(math.isfinite, (a.start, a.gain_db, a.fade_in, a.fade_out))) or min(a.start, a.fade_in, a.fade_out) < 0 or a.gain_db > 0:
        p.error('invalid audio settings')
    if a.output.suffix.lower() != '.mp4' or a.output.exists() or a.output.resolve() in (a.video.resolve(), a.bgm.resolve()):
        p.error('output must be a new MP4 file')
    try:
        d, video_offset = stream_timing(a.video, 'video')
        bgm_duration, _ = stream_timing(a.bgm, 'audio')
    except ValueError as error:
        p.error(str(error))
    if a.start + d > bgm_duration + 0.02 or a.fade_in + a.fade_out > d:
        p.error('BGM too short or invalid fade lengths; select another interval')
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.output.parent) as tmp:
        dst = Path(tmp) / 'candidate.mp4'
        af = f'asetpts=PTS-STARTPTS,atrim=start={a.start}:duration={d},asetpts=PTS-STARTPTS,volume={a.gain_db}dB'
        if a.fade_in:
            af += f',afade=t=in:d={a.fade_in}'
        if a.fade_out:
            af += f',afade=t=out:st={d-a.fade_out}:d={a.fade_out}'
        af += ',alimiter=limit=0.85:level=0:latency=1'
        run('ffmpeg', '-nostdin', '-v', 'error', '-itsoffset', str(-video_offset), '-i', str(a.video), '-i', str(a.bgm), '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-af', af, '-c:a', 'aac', '-b:a', '192k', '-ac', '2', '-t', str(d), '-movflags', '+faststart', str(dst))
        out = probe(dst)['streams']
        au = [s for s in out if s['codec_type'] == 'audio']
        if len(au) != 1 or abs(float(au[0]['duration']) - d) > .05 or video_hash(a.video) != video_hash(dst):
            raise RuntimeError('audio duration or video packet verification failed')
        run('ffmpeg', '-v', 'error', '-xerror', '-i', str(dst), '-f', 'null', '-')
        samples = array.array('f', run('ffmpeg', '-v', 'error', '-i', str(dst), '-map', '0:a:0', '-ac', '2', '-ar', '16000', '-f', 'f32le', '-'))
        if sys.byteorder != 'little':
            samples.byteswap()
        peak = max(map(abs, samples), default=0)
        rms = math.sqrt(sum(x*x for x in samples) / max(1, len(samples)))
        if not math.isfinite(rms) or not math.isfinite(peak) or rms <= 1e-6 or peak >= 1:
            raise RuntimeError('audio is silent, non-finite or clipped')
        dst.rename(a.output)
    print(json.dumps({'output': str(a.output), 'videoSeconds': d, 'bgmStart': a.start, 'gainDb': a.gain_db, 'videoPacketsUnchanged': True, 'fullDecode': True, 'samplePeak': peak, 'rmsDbfs': 20*math.log10(rms), 'listeningReview': 'not_checked'}))


if __name__ == '__main__':
    main()
