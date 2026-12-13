"""Repack the Blender MP4 for progressive playback. No media re-encoding."""
import struct
from pathlib import Path
import sys
def u(a,p):return struct.unpack_from('>I',a,p)[0]
def walk(a,start=0,stop=None):
    if stop is None:stop=len(a)
    i=start
    while i+8<=stop:
        n=u(a,i)
        if n==1:n=struct.unpack_from('>Q',a,i+8)[0]
        if n==0:n=stop-i
        assert i+n<=stop and n>=8
        yield a[i+4:i+8].decode('latin1'),i,n
        i+=n
def check(a):
    tracks=[]
    def desc(x,y):
        for name,i,n in walk(a,x,y):
            if name in ('moov','mdia','stbl','trak','minf'):desc(i+8,i+n)
            if name=='mdhd':
                assert a[i+8]==0
                rate=u(a,i+20);duration=u(a,i+24)
                print('track duration',duration/rate,'s, scale',rate)
                assert abs(duration/rate-180)<.055
            if name=='stsd':
                typ=a[i+20:i+24]
                tracks.append(typ)
                print(typ)
                if typ==b'avc1':
                    sizes=struct.unpack_from('>HH',a,i+48)
                    print(sizes)
                    assert sizes==(1152,864)
            if name=='stsz':
                print('samples',u(a,i+16))
                if tracks[-1]==b'avc1':assert u(a,i+16)==5400
            if name=='stco':
                for j in range(u(a,i+12)):
                    offset=u(a,i+16+j*4)
                    assert any(start+8<=offset<start+size for ty,start,size in walk(a) if ty=='mdat')
    desc(0,len(a))
    assert set(tracks)=={b'avc1',b'mp4a'}
def finish(src,dst):
    a=Path(src).read_bytes()
    check(a)
    atoms=list(walk(a))
    print(atoms)
    _,off,length=next(row for row in atoms if row[0]=='moov')
    _,m,_=next(row for row in atoms if row[0]=='mdat')
    if m<off:
        mov=bytearray(a[off:off+length])
        def shift(x,y):
            for tag,i,n in walk(mov,x,y):
                if tag in ('moov','mdia','stbl','trak','minf'):shift(i+8,i+n)
                if tag in ('stco','co64'):
                    fmt='>I' if tag=='stco' else '>Q'
                    for j in range(u(mov,i+12)):
                        loc=i+16+j*struct.calcsize(fmt)
                        pos=struct.unpack_from(fmt,mov,loc)[0]
                        assert m<=pos<off
                        struct.pack_into(fmt,mov,loc,pos+length)
        shift(0,len(mov))
        a=a[:m]+mov+a[m:off]+a[off+length:]
    check(a)
    Path(dst).write_bytes(a)
if __name__=='__main__':
    root=Path(__file__).resolve().parent
    src=Path(sys.argv[1]) if len(sys.argv)>1 else root/'raw.mp4'
    dst=Path(sys.argv[2]) if len(sys.argv)>2 else root/'Undertow.mp4'
    if not src.is_absolute(): src=root/src
    if not dst.is_absolute(): dst=root/dst
    finish(src,dst)
