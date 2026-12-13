"""Run inside Blender 5.2 in background mode. Inputs are already display-referred."""
import sys
import bpy
from pathlib import Path
root=Path(__file__).resolve().parent
preview='--preview' in sys.argv
fps=15 if preview else 30
folder='rush' if preview else 'frames'
s=bpy.context.scene
r=s.render
r.resolution_x=640 if preview else 1152
r.resolution_y=480 if preview else 864
r.resolution_percentage=100
r.fps=fps
r.fps_base=1.
s.frame_start=1
s.frame_end=(180*fps)
s.view_settings.view_transform='Standard'
s.view_settings.look='None'
s.sequencer_colorspace_settings.name='sRGB'
r.use_sequencer=True
seq=s.sequence_editor_create().strips
img=seq.new_image('Control track',str(root/folder/'0000.png'),1,1)
for i in range(1,(180*fps)):
    img.elements.append('%04d.png'%i)
img.frame_final_duration=(180*fps)
wav=seq.new_sound('Hi-Fi',str(root/'field.wav'),2,1)
print('Strips',img.frame_final_duration,wav.frame_final_duration,flush=True)
if hasattr(r.image_settings,'media_type'):r.image_settings.media_type='VIDEO'
r.image_settings.file_format='FFMPEG'
r.image_settings.color_mode='RGB'
ff=r.ffmpeg
ff.format='MPEG4'
ff.codec='H264'
ff.constant_rate_factor='CUSTOM'
ff.custom_constant_rate_factor=26 if preview else 26
ff.ffmpeg_preset='GOOD'
ff.gopsize=30
ff.audio_codec='AAC'
ff.audio_mixrate=48000
ff.audio_bitrate=160 if preview else 224
ff.audio_channels='STEREO'
r.filepath=str(root/('preview.mp4' if preview else 'raw.mp4'))
r.use_file_extension=False
bpy.ops.render.render(animation=True)
