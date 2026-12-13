import sys,os,hashlib,time
from pathlib import Path
import numpy as np
from PIL import Image
import setbuild as sb
from compute import Array,build,sync
ROOT=Path(__file__).resolve().parent
start=time.time()
def log(*s):print('%.2fs'%(time.time()-start),*s,flush=True)
def setup(run,quality,bath=0):
    import baths
    objects,tiles,near=baths.scene() if bath else sb.scene()
    density,steps,gather=(13,32,160) if quality else (10,12,64)
    if bath:density,steps,gather=10,92,144
    faces,tags,count=sb.atlas(objects,density,bath)
    bvh=sb.tree(objects,tags)
    data=[Array(x) for x in (bvh,faces,near,tiles)]
    o,f,l,t=data
    name=ROOT/('cache'+hashlib.md5(bvh.tobytes()+near.tobytes()+faces.tobytes()+(ROOT/'negative.cu').read_bytes().split(b'// SURFACES')[0]).hexdigest()[:13]+'.npy')
    if name.exists():
        tex=Array(np.load(name))
    else:
        ids=np.zeros(count,np.int32)
        for i,face in enumerate(faces):
            j=int(face[0,3])
            if j>=0:ids[j:j+int(face[2,3]*face[3,3])]=i
        ind=Array(ids)
        a,b,c=[Array(count*16) for _ in range(3)]
        def batched(kernel,*args):
            for first in range(0,count,32768):
                end=min(count,first+32768)
                run(kernel,end-first,first,end,ind,f,o,*args)
                if first%131072==0:sync()
            sync()
        log('baking',count,'samples')
        batched('irradiance',l,a,steps,bath)
        log('area lights done')
        for it in range(3):
            batched('bounce',a if it==0 else c,a,b,gather,it,bath)
            b,c=c,b
            log('diffuse pass',it+1)
        if bath:
            batched("smoothBake",c,b);b,c=c,b
        tex=c
        x=tex.get(np.empty((count,4),'f'))
        np.save(name,x)
        log('map',name.name,np.percentile(x[:,1],[1,10,50,90,99,100]))
    return data+[tex]
if __name__=='__main__':
    run=build(ROOT/"negative.cu")
    log('GPU ready')
    if '--bath' in sys.argv:
        data=setup(run,True,1);sys.exit(0)
    data={}
    log('location ready')

    from timeline import camera,entity,waves
    import argparse
    import concurrent.futures
    parser=argparse.ArgumentParser()
    parser.add_argument('--fast',action='store_true')
    parser.add_argument('--times',type=float,nargs='+')
    parser.add_argument('--width',type=int,default=1152)
    parser.add_argument('--samples',type=int,default=9)
    parser.add_argument('--out',default='frames')
    parser.add_argument('--start',type=int,default=0)
    parser.add_argument('--end',type=int,default=5400)
    parser.add_argument('--preview',action='store_true')
    opts=parser.parse_args()
    if opts.preview: opts.width,opts.samples,opts.out=640,3,'rush'
    stride=2 if opts.preview else 1
    W=opts.width;Y=W*3//4;N=W*Y
    assert W%128==0
    cams=Array(64*64);negative=Array(N*16);tv=Array(N*3)
    pos=Array(16);figure=Array(8192*96);rings=Array(9*16)
    blur=[Array(N*16//(2**(i+1))**2) for i in range(5)]
    glows=[Array(N*16//n**2) for n in (4,16,32)]
    buf=Array(N);previous=Array(N*16);color=Array(N*16)
    folder=Path(opts.out)
    if not folder.is_absolute(): folder=ROOT/folder
    folder.mkdir(parents=True,exist_ok=True)
    def writefile(im,path):
        Image.fromarray(im).save(path,compress_level=1)
    pool=concurrent.futures.ThreadPoolExecutor(4)
    items=[]
    nframes=0
    for t in (opts.times or np.arange(opts.start,opts.end,stride)/30):
        frame=int(round(t*30))
        bath=int(45<=t<151)
        if bath not in data:data[bath]=setup(run,True,bath)
        et,ep=entity(t-.00435)
        overlap=int(len(et)>1)
        if overlap:
            alt,_=entity(t+.00435)
            if len(alt)>1:
                assert len(et)<4096 and len(alt)<4096
                buffer=np.zeros((4096+len(alt),6,4),'f')
                buffer[:len(et)]=et;buffer[4096:]=alt;et=buffer
            else:overlap=0
        ep=np.array([*ep,overlap],'f')
        rings.put(waves(t))
        figure.put(et);pos.put(ep)
        shutter=.0147
        track=np.stack([camera(tt) for tt in np.linspace(t-shutter/2,t+shutter/2,64)])
        cams.put(track)
        ns=opts.samples
        rot=np.linalg.norm(track[-1,1,:3]-track[0,1,:3])
        ns=max(ns,min(14 if opts.preview else 36,int(rot*196)+3))
        # A shorter integration is sufficient on the steadier walk.
        if not opts.preview and t<120: ns=max(min(6,ns),min(32,int(rot*197)+2))
        run('film',N,W,Y,ns,*data[bath],figure,pos,cams,negative,frame,rings,bath)
        for i in range(5):
            n=2**(i+1)
            run('resize',N//n**2,W//n,Y//n,negative if i==0 else blur[i-1],blur[i])
        for j,i in enumerate((1,3,4)):
            n=2**(i+1)
            run('blur',N//n**2,W//n,Y//n,blur[i],buf,0)
            run('blur',N//n**2,W//n,Y//n,buf,glows[j],1)
        run('develop',N,W,Y,negative,*glows,color,previous,frame if nframes and not opts.times else -frame-1)
        run('tape',N,W,Y,color,tv,frame,t)
        a=tv.get(np.empty((Y,W,3),'uint8'))
        previous,color=color,previous
        items.append(pool.submit(writefile,a,folder/('%04d.png'%(frame//stride))))
        if len(items)>9:items.pop(0).result()
        nframes+=1
        if opts.times or frame%20==0:log(frame,'ns',ns,'EV',round(a.mean(),2))
    for i in items:i.result()
    pool.shutdown()
    log('finished',nframes)
