import bpy,aud
import numpy as np
from pathlib import Path
root=Path(__file__).resolve().parent
path=str(root/'Undertow.mp4')
s=bpy.context.scene
r=s.render
r.resolution_x=1152
r.resolution_y=864
r.resolution_percentage=100
r.fps=30
r.fps_base=1.
s.frame_start=1
s.frame_end=5400
s.view_settings.view_transform='Standard'
s.sequencer_colorspace_settings.name='sRGB'
r.use_sequencer=True
seq=s.sequence_editor_create().strips
m=seq.new_movie('Review',path,1,1)
print(m.frame_duration,m.fps,m.elements[0].orig_width,m.elements[0].orig_height)
for frame in [0,85,407,749,1070,1324,1451,1740,1845,2093,2340,2540,2850,3231,3420,3567,3603,3620,3655,3921,4110,4289,4459,4478,4560,4631,4811,5014,5210,5301,5334,5345,5399]:
    s.frame_set(frame+1)
    r.filepath=str(root/'proof'/('%04d.png'%frame))
    bpy.ops.render.render(write_still=True)
a=aud.Sound.file(path)
wave=a.data()
print('decoded',wave.shape,'RMS',np.sqrt((wave**2).mean()),'Peak',np.max(np.abs(wave)))
print('by second', [round(float(np.mean(seg*seg))**.5,3) for seg in np.array_split(wave,180)])
print('stereo',np.corrcoef(wave.T) if wave.ndim==2 and wave.shape[1]==2 else 'unknown')
