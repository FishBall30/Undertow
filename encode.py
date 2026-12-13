"""Encode PNG sequence + field.wav into MP4.

Supports two backends:
1. Blender 4.x/5.x background mode (when invoked via `blender -b ... --python encode.py`).
2. Standalone Python + FFmpeg (when invoked directly via `python encode.py [--preview]`).
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent


def find_ffmpeg(explicit=None):
    candidates = []
    if explicit:
        candidates.append(explicit)
    for env_key in ('FFMPEG_PATH', 'IMAGEIO_FFMPEG_EXE'):
        if os.environ.get(env_key):
            candidates.append(os.environ[env_key])
    which_ff = shutil.which('ffmpeg')
    if which_ff:
        candidates.append(which_ff)
    try:
        import imageio_ffmpeg
        candidates.append(imageio_ffmpeg.get_ffmpeg_exe())
    except Exception:
        pass
    candidates.extend([
        r'C:\Program Files (x86)\WMeiPlayer\ffmpeg.exe',
        r'C:\Program Files\WMeiPlayer\ffmpeg.exe',
        r'C:\ffmpeg\bin\ffmpeg.exe',
        r'D:\ffmpeg\bin\ffmpeg.exe',
    ])
    for c in candidates:
        if c and Path(c).is_file():
            return str(Path(c))
    raise FileNotFoundError(
        "未找到 FFmpeg 可执行文件，也未在 Blender 环境中运行。\n"
        "请安装 FFmpeg（或安装 Blender 5.2 / `pip install imageio-ffmpeg`），"
        "或通过 `--ffmpeg <ffmpeg.exe路径>` / 环境变量 `FFMPEG_PATH` 指定路径。"
    )


def encode_blender(preview):
    import bpy
    fps = 15 if preview else 30
    folder = 'rush' if preview else 'frames'
    total = 180 * fps
    s = bpy.context.scene
    r = s.render
    r.resolution_x = 640 if preview else 1152
    r.resolution_y = 480 if preview else 864
    r.resolution_percentage = 100
    r.fps = fps
    r.fps_base = 1.0
    s.frame_start = 1
    s.frame_end = total
    s.view_settings.view_transform = 'Standard'
    s.view_settings.look = 'None'
    s.sequencer_colorspace_settings.name = 'sRGB'
    r.use_sequencer = True
    se = s.sequence_editor_create()
    seq = getattr(se, 'strips', None) or se.sequences
    img = seq.new_image('Control track', str(root / folder / '0000.png'), 1, 1)
    for i in range(1, total):
        img.elements.append('%04d.png' % i)
    img.frame_final_duration = total
    wav = seq.new_sound('Hi-Fi', str(root / 'field.wav'), 2, 1)
    print('Strips', img.frame_final_duration, wav.frame_final_duration, flush=True)
    if hasattr(r.image_settings, 'media_type'):
        r.image_settings.media_type = 'VIDEO'
    r.image_settings.file_format = 'FFMPEG'
    r.image_settings.color_mode = 'RGB'
    ff = r.ffmpeg
    ff.format = 'MPEG4'
    ff.codec = 'H264'
    ff.constant_rate_factor = 'CUSTOM'
    ff.custom_constant_rate_factor = 26
    ff.ffmpeg_preset = 'GOOD'
    ff.gopsize = 30
    ff.audio_codec = 'AAC'
    ff.audio_mixrate = 48000
    ff.audio_bitrate = 160 if preview else 224
    ff.audio_channels = 'STEREO'
    r.filepath = str(root / ('preview.mp4' if preview else 'raw.mp4'))
    r.use_file_extension = False
    bpy.ops.render.render(animation=True)


def encode_ffmpeg(preview, ffmpeg_arg=None):
    fps = 15 if preview else 30
    folder = 'rush' if preview else 'frames'
    total = 180 * fps
    frames_dir = root / folder
    wav_path = root / 'field.wav'
    out_path = root / ('preview.mp4' if preview else 'raw.mp4')

    if not wav_path.is_file():
        raise FileNotFoundError(f"缺少音频文件: {wav_path}，请先运行 sound.py")
    missing = [i for i in range(total) if not (frames_dir / ('%04d.png' % i)).is_file()]
    if missing:
        sample = ', '.join('%04d.png' % i for i in missing[:5])
        raise FileNotFoundError(
            f"目录 {frames_dir} 缺少 {len(missing)}/{total} 帧画面（例如: {sample}）。"
            f"请先完成 render.py（或 proxy.py）生成全部帧。"
        )

    ffmpeg = find_ffmpeg(ffmpeg_arg)
    print(f'Encoding {total} frames ({fps} fps) + {wav_path.name} -> {out_path.name} via {ffmpeg}', flush=True)
    cmd = [
        ffmpeg, '-y', '-hide_banner', '-loglevel', 'warning', '-stats',
        '-thread_queue_size', '1024',
        '-framerate', str(fps),
        '-start_number', '0',
        '-t', '180',
        '-i', str(frames_dir / '%04d.png'),
        '-thread_queue_size', '1024',
        '-t', '180',
        '-i', str(wav_path),
        '-map', '0:v:0',
        '-map', '1:a:0',
        '-c:v', 'libx264',
        '-preset', 'medium',
        '-crf', '26',
        '-g', '30',
        '-pix_fmt', 'yuv420p',
        '-c:a', 'aac',
        '-ar', '48000',
        '-ac', '2',
        '-b:a', '160k' if preview else '224k',
        str(out_path),
    ]
    subprocess.run(cmd, check=True)
    print(f'Encoded successfully: {out_path}', flush=True)


if __name__ == '__main__':
    preview = '--preview' in sys.argv
    ffmpeg_arg = None
    if '--ffmpeg' in sys.argv:
        idx = sys.argv.index('--ffmpeg')
        if idx + 1 < len(sys.argv):
            ffmpeg_arg = sys.argv[idx + 1]
    use_blender = '--ffmpeg' not in sys.argv
    if use_blender:
        try:
            import bpy  # noqa: F401
        except ImportError:
            use_blender = False
    if use_blender:
        encode_blender(preview)
    else:
        encode_ffmpeg(preview, ffmpeg_arg)
