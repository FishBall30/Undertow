"""Decode proof frames and inspect stereo audio levels from Undertow.mp4.

Supports both Blender background mode (`bpy` + `aud`) and standalone Python + FFmpeg.
"""
import subprocess
import sys
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parent
FRAMES = [0, 85, 407, 749, 1070, 1324, 1451, 1740, 1845, 2093, 2340, 2540, 2850, 3231, 3420, 3567, 3603, 3620, 3655, 3921, 4110, 4289, 4459, 4478, 4560, 4631, 4811, 5014, 5210, 5301, 5334, 5345, 5399]


def review_blender(path):
    import bpy, aud
    (root / 'proof').mkdir(exist_ok=True)
    s = bpy.context.scene
    r = s.render
    r.resolution_x = 1152
    r.resolution_y = 864
    r.resolution_percentage = 100
    r.fps = 30
    r.fps_base = 1.0
    s.frame_start = 1
    s.frame_end = 5400
    s.view_settings.view_transform = 'Standard'
    s.sequencer_colorspace_settings.name = 'sRGB'
    r.use_sequencer = True
    se = s.sequence_editor_create()
    seq = getattr(se, 'strips', None) or se.sequences
    m = seq.new_movie('Review', str(path), 1, 1)
    print(m.frame_duration, m.fps, m.elements[0].orig_width, m.elements[0].orig_height)
    for frame in FRAMES:
        s.frame_set(frame + 1)
        r.filepath = str(root / 'proof' / ('%04d.png' % frame))
        bpy.ops.render.render(write_still=True)
    a = aud.Sound.file(str(path))
    wave = a.data()
    print('decoded', wave.shape, 'RMS', np.sqrt((wave ** 2).mean()), 'Peak', np.max(np.abs(wave)))
    print('by second', [round(float(np.mean(seg * seg)) ** .5, 3) for seg in np.array_split(wave, 180)])
    print('stereo', np.corrcoef(wave.T) if wave.ndim == 2 and wave.shape[1] == 2 else 'unknown')


def review_ffmpeg(path, ffmpeg_arg=None):
    from encode import find_ffmpeg
    if not path.is_file():
        raise FileNotFoundError(f"找不到成片文件: {path}，请先运行 encode.py 和 finish.py")
    ffmpeg = find_ffmpeg(ffmpeg_arg)
    proof_dir = root / 'proof'
    proof_dir.mkdir(exist_ok=True)
    tmp_dir = proof_dir / '_tmp_extract'
    tmp_dir.mkdir(exist_ok=True)
    for f in tmp_dir.glob('*.png'):
        f.unlink()

    select_expr = '+'.join(f'eq(n\\,{n})' for n in FRAMES)
    subprocess.run([
        ffmpeg, '-y', '-hide_banner', '-loglevel', 'warning',
        '-i', str(path),
        '-vf', f"select='{select_expr}'",
        '-vsync', '0',
        str(tmp_dir / '%04d.png'),
    ], check=True)
    extracted = sorted(tmp_dir.glob('*.png'))
    assert len(extracted) == len(FRAMES), f"期望抽取 {len(FRAMES)} 帧，实际得到 {len(extracted)} 帧"
    for src_img, frame in zip(extracted, FRAMES):
        dst_img = proof_dir / ('%04d.png' % frame)
        if dst_img.exists():
            dst_img.unlink()
        src_img.replace(dst_img)
    tmp_dir.rmdir()
    print(f'Extracted {len(FRAMES)} proof frames to {proof_dir}', flush=True)

    proc = subprocess.run([
        ffmpeg, '-hide_banner', '-loglevel', 'error',
        '-i', str(path),
        '-vn', '-f', 'f32le', '-ac', '2', '-ar', '48000', 'pipe:1',
    ], capture_output=True, check=True)
    wave = np.frombuffer(proc.stdout, dtype=np.float32).reshape(-1, 2)
    print('decoded', wave.shape, 'RMS', float(np.sqrt((wave ** 2).mean())), 'Peak', float(np.max(np.abs(wave))))
    print('by second', [round(float(np.mean(seg * seg)) ** .5, 3) for seg in np.array_split(wave, 180)])
    print('stereo', np.corrcoef(wave.T) if wave.ndim == 2 and wave.shape[1] == 2 else 'unknown')


if __name__ == '__main__':
    path = root / 'Undertow.mp4'
    ffmpeg_arg = None
    if '--ffmpeg' in sys.argv:
        idx = sys.argv.index('--ffmpeg')
        if idx + 1 < len(sys.argv):
            ffmpeg_arg = sys.argv[idx + 1]
    use_blender = '--ffmpeg' not in sys.argv
    if use_blender:
        try:
            import bpy, aud  # noqa: F401
        except ImportError:
            use_blender = False
    if use_blender:
        review_blender(path)
    else:
        review_ffmpeg(path, ffmpeg_arg)
