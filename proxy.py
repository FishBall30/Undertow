"""Half the temporal samples, scaled from the finished frames."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parent
(ROOT/"rush").mkdir(exist_ok=True)
def proxy(i):
    with Image.open(ROOT/'frames'/('%04d.png'%(2*i))) as im:
        im.resize((640,480),Image.Resampling.LANCZOS).save(ROOT/'rush'/('%04d.png'%i),compress_level=1)
with ThreadPoolExecutor(7) as ex:
    for i,x in enumerate(ex.map(proxy,range(2700))):
        if i%200==0:print(i,flush=True)
