"""Blocking, dressed sets and spatial acceleration. Units are metres, z is up."""
import numpy as np
from math import pi,sin,cos
from scipy.spatial.transform import Rotation as Rot
H=2.78
I=np.eye(3)
def turn(x=0,y=0,z=0):
    return Rot.from_euler('xyz',(x,y,z),degrees=True).as_matrix()
def box(objects,c,d,mat=1,r=I,tag=0):
    objects.append((np.array(c,float), np.array(d)*.5, {7:4,8:5,17:7,18:8}.get(mat,mat), r, tag))
def rod(ob,a,b,r,m,t=0):
    a,b=np.array(a),np.array(b)
    v=b-a
    length=np.linalg.norm(v)
    v/=length
    u=np.cross(v,[1,0,0] if abs(v[0])<.85 else [0,1,0])
    u/=np.linalg.norm(u)
    basis=np.array([u,np.cross(v,u),v]).T
    box(ob,(a+b)*.5,(2*r,2*r,length),m+10 if m in [7,8] else m,basis,t)

def tree(objects,faceids=None):
    if not objects:return np.zeros((1,6,4),np.float32)
    A=np.array([o[0] for o in objects])
    D=np.array([abs(o[3])@o[1] for o in objects])
    lo,hi=A-D-.0002,A+D+.0002
    nodes=np.zeros((2*len(objects)-1,6,4),np.float32)
    def node(k,ids):
        a,b=lo[ids].min(0),hi[ids].max(0)
        n=nodes[k]
        n[0,:3],n[1,:3]=a,b
        if len(ids)==1:
            i=ids[0]
            c,d,m,r,t=objects[i]
            n[1,3]=m
            n[2,:3]=c
            n[2,3]=faceids[i] if faceids is not None and i in faceids else t
            n[3:,:3]=r.T
            n[3:,3]=d
            end=k+1
        else:
            k1=k+1
            # Surface-area heuristic
            best=1e50
            if faceids is None:
                order=ids[A[ids,int((b-a).argmax())].argsort()]
                left,right=order[:len(ids)//2],order[len(ids)//2:]
            for ax in range(3 if faceids is not None else 0):
                order=ids[A[ids,ax].argsort()]
                def scores(order):
                    ext=np.maximum.accumulate(hi[order],0)-np.minimum.accumulate(lo[order],0)
                    return (ext*np.roll(ext,1,axis=1)).sum(axis=1)*np.arange(1,len(order)+1)
                costs=scores(order)[:-1]+scores(order[::-1])[-2::-1]
                j=int(costs.argmin())
                if costs[j]<best: best=costs[j]; left=order[:j+1];right=order[j+1:]
            end=node(node(k1,left),right)
        n[0,3]=end
        return end
    node(0,np.arange(len(objects)))
    return nodes

def atlas(objects,density=13,bath=False):
    faces=[]
    tags={}
    count=0
    for i,(c,d,m,r,_) in enumerate(objects):
        if m>3: continue
        tags[i]=len(faces)
        for j in range(6):
            ax=j//2
            nn=I[ax]*(1 if j%2==0 else -1)
            u=1 if ax==0 else 0
            v=1 if ax==2 else 2
            w,h=max(2,int(np.ceil(d[u]*density*2))+1),max(2,int(np.ceil(d[v]*density*2))+1)
            origin=c+nn*d-I[u]*d[u]-I[v]*d[v]
            faces.append([(*origin,count),(*nn,m),(*(I[u]*d[u]*2/(w-1)),w),(*(I[v]*d[v]*2/(h-1)),h)])
            if bath and (m==1 or m==2 and j!=5) or m==1 and j<=3 or m==2 and j==4 or m==3 and j==5:
                count+=w*h
            else: faces[-1][0]=(*origin,-1)
    return np.array(faces,'f'),tags,count

def chair(ob,place,R):
    def add(c,d,m=7,rt=I): box(ob,place+R@c,d,m,R@rt)
    def wire(a,b,r,m):rod(ob,place+R@a,place+R@b,r,m)
    add([0,0,.447],[.476,.465,.078],6)
    add([0,0,.401],[.448,.44,.035])
    add([0,.226,.73],[.45,.068,.387],6,turn(-8))
    add([0,.258,.73],[.423,.043,.343],7,turn(-8))
    add([0,.241,.496],[.065,.04,.265])
    add([0,.1,.358],[.14,.257,.055])
    add([0,0,.225],[.071,.071,.28])
    for a in range(5):
        rt=turn(z=a*72)
        wire(rt@[0,0,.133],rt@[.304,0,.073],.021,7)
        add(rt@[.303,0,.044],[.026,.028,.05])
        for y in [-.017,.017]:wire(rt@[.315,y-.006,.033],rt@[.315,y+.006,.033],.027,7)
    for k in [-1,1]:
        add([k*.234,.023,.487],[.032,.042,.226])
        add([k*.247,0,.608],[.057,.282,.031])

def filing(ob,place,R):
    def add(c,d,m=9):box(ob,place+R@c,d,m,R)
    add([0,0,0],[.476,.605,1.312])
    for j in range(4):
        z=.485-.317*j
        y=-.31-(.27 if j==1 else 0)
        add([0,y,z],[.45,.04,.303])
        add([0,y-.025,z+.056],[.108,.01,.043],8)
        add([0,y-.031,z+.056],[.089,.001,.028],10)
        add([0,y-.057,z-.013],[.14,.014,.016],8)
        for x in [-.063,.063]:
            add([x,y-.031,z-.013],[.014,.05,.016],8)
        if j==1:
            for k in [-1,1]:add([k*.205,y+.16,z-.039],[.018,.3,.2],7)
            for k in range(9):add([0,y+.01+k*.03,z-.028+sin(k*3)*.027],[.39,.025,.22],10)

def scene():
    rng=np.random.default_rng(62)
    ob=[]
    box(ob,[0,-5,-.1],[78,122,.2],2)
    box(ob,[12,25,H+.1],[52,62,.2],3)
    def wall(x1,y1,x2,y2):
        box(ob,[(x1+x2)/2,(y1+y2)/2,H*.5],[abs(x2-x1),abs(y2-y1),H])
    def X(x,y1,y2,w=.24):wall(x-.5*w,y1,x+.5*w,y2)
    def Y(y,x1,x2,w=.24):wall(x1,y-.5*w,x2,y+.5*w)
    def col(x,y,a=.72,b=.72):X(x,y-b*.5,y+b*.5,a)
    X(-13,-10,55);X(37,-10,55);Y(55,-13,37)
    # The cathedral of columns. Only an aperture the size of a corridor connects the sets.
    Z=9.15
    box(ob,[0,-36,Z+.1],[78,60,.2],3)
    def tall(x,y,w,d):box(ob,[x,y,Z*.5],[w,d,Z])
    tall(-20.65,-5.88,38.4,.24);tall(20.65,-5.88,38.1,.24)
    box(ob,[0,-5.88,(H+Z)/2],[3.5,.24,Z-H])
    tall(-37,-35,.38,60);tall(37,-35,.38,60);tall(0,-65,75,.3)
    for ix in range(-5,5):
        for j in range(7):
            x=7.32*(ix+.5)
            y=-15.25-7.32*j
            tall(x,y,1.14,1.14)
            box(ob,[x,y,Z-.19],[1.54,1.54,.38])
            box(ob,[x,y,.12],[1.26,1.26,.24])
    # Return of a familiar doorway in a space far too large for it.
    # A tiled throat ending in light, visible only on the first pass
    for k in [-1,1]:
        box(ob,[1.31*k,-28.21,1.77],[.48,3.3,3.54],15)
        box(ob,[1.08*k,-26.49,1.51],[.135,.21,3.02],9)
        box(ob,[1.04*k,-26.531,1.4],[.042,.19,2.80],8)
    box(ob,[0,-28.21,3.29],[2.46,3.3,.52],15)
    box(ob,[0,-26.53,2.95],[2.35,.21,.14],9)
    box(ob,[0,-26.531,3.29],[.72,.27,.157],14)
    box(ob,[0,-29.72,1.5],[2.2,.095,3.1],14)
    # Entrance, open maze and a throat closing to 2.6 m
    X(-1.54,-6,.92);X(1.71,-6,1.6);Y(-2,3.4,10)
    col(-1.78,2.16,1.02,1.28);Y(3.06,3.55,9.5);X(4.16,3,8)
    X(-1.3,5.7,10.82,.32);Y(5.86,-5,-1.3,.32)
    X(1.86,4.78,9.28,.36);Y(9.10,1.86,5.73,.36)
    X(-5.3,7.95,16.6);Y(13.6,-9.6,-6);Y(15.52,-5.4,-1.05,.48)
    col(1.78,12.98,.86,.96);col(5.6,13,.86,.96);col(9.42,13,.86,.96)
    X(3.58,15.03,18.64,.34);Y(18.47,3.48,7.4,.34)
    X(-2.55,17.27,21.96);Y(21.8,-7.4,3.7,.32)
    # Right turn, upside-down waiting area
    X(5.96,21.99,26.8);Y(22.11,5.96,10.16)
    col(8.86,17.72,.8,1.85);X(11.52,14.6,18.34,.5);Y(18.09,11.5,14.54,.5)
    Y(21.62,12.63,15.1);X(14.98,21.5,25)
    Y(17.05,16.2,21.54);X(19.18,17,23.3,.35)
    X(21.6,20.2,25.85);Y(25.7,19.11,26.64)
    # Cross corridors
    X(15.42,26.51,30.72,.48);Y(26.7,11.68,15.66,.4)
    X(18.64,25.7,32.31,.32);Y(30.56,18.55,22.79)
    col(15.06,33,.88,.88);col(19.19,35.0,1.36,.84)
    Y(38.02,13.76,21.22,.38); X(20.97,37.99,45.38)
    Y(33.41,6.32,13.19);X(11.01,30.08,33.4)
    # The impossible archive
    X(10.57,38.37,43.33,.32); Y(38.46,6.9,10.54)
    X(5.31,32.44,34.66,.46);col(5.4,38.09,.84,.9)
    Y(34.19,-2.54,3.51,.42); X(-2.43,29.75,34.4)
    X(1.73,38.92,42.98,.36);Y(39.05,1.68,4.02)
    X(-1.41,38.23,45.9,.31);Y(38.36,-6.43,-1.3)
    Y(45.42,-1.45,4.11,.33);X(3.94,40.92,45.46,.33)
    Y(41.16,-7.92,-4.06);X(-6.43,31.75,38.47)
    # layers of peripheral space
    for x,y,w,h in [(-7,0,6,.27),(-7.5,6,.26,6),(-9,10,6,.3),(-9,20,.36,11),(-4,25,9,.3),(.2,26.6,.73,.73),(3,29,.62,5),(-5.2,30,6,.24),(-9.3,34,.27,14),(8.63,28,.7,.7),(8.76,24,.82,.82),(11,9,.35,5),(7,6,4,.25),(9.56,15.1,4,.25),(14,10,5,.4),(16,13,.3,4),(24,16,.27,10),(25,20,4,.29),(24,31,.43,8),(27,36,7,.32),(25,39,.81,.81),(8,45,.36,6),(12.4,47,6,.34),(-4.14,46,4,.25),(16.5,42,1.1,3.63),(30,16,.6,22),(31,41,.7,15)]:
        col(x,y,w,h)
    # A sealed service door with its sill above head height on the other side
    def door(x,y,z,angle):
        R=turn(z=angle)
        def add(c,d,m):box(ob,np.array([x,y,z])+R@c,d,m,R)
        add([0,0,1.051],[.969,.031,2.102],7)
        add([0,-.017,1.042],[.918,.03,2.066],11)
        for side in [-1,1]:add([side*.501,-.032,1.06],[.064,.094,2.13],9)
        add([0,-.03,2.14],[1.066,.09,.067],9)
        add([0,-.032,.019],[1.06,.114,.038],8)
        add([.35,-.053,.961],[.086,.052,.147],8)
        add([.35,-.096,.976],[.046,.055,.046],8)
        add([.286,-.125,.976],[.164,.028,.029],8)
        add([0,-.038,1.57],[.268,.02,.099],7)
        add([0,-.049,1.57],[.226,.005,.074],12)
    door(.99,21.64,.92,0)
    door(19,19.8,.0,-90)
    door(3.66,-15.821,1.76,0)
    door(-3.66,-23.141,.34,0)
    for i,(x,y,a) in enumerate([(-.51,13.15,33),(.17,13.77,-11),(-.06,12.9,-32),(.94,12.1,19)]):
        R=turn(z=a)
        for z,w,m in [(.004,.266,11),(.012,.215,10)]:
            box(ob,[x,y,z],[w,.346,.005],m,R)
        box(ob,[x,y,.018],[.243,.325,.003],11,R@turn(z=8))
        box(ob,np.array([x,y,.021])+R@[0,.078,0],[.145,.038,.002],10,R)
    def outlet(x,y,ang=0,z=.284):
        R=turn(z=ang)
        box(ob,np.array([x,y,z])+R@[0,-.009,0],[.084,.018,.131],13,R)
    for val in [(-1.14,7,90),(1.68,8.4,-90),(-.31,21.64,0),(6.8,21.99,0),(15.66,28.13,90),(18.48,29.27,-90),(.39,45.255,0),(-1.255,42.4,90),(1.55,40.2,-90),(2.76,34.4,180),(9.5,38.34,0)]:
        outlet(*val)
    outlet(-.17,45.255,0,1.43)
    # Three more high up, like a broken repeat in the wall
    for iz in range(3):outlet(-.17,45.255,0,1.61+iz*.18)
    # Casters and part of each column disappear above the suspended ceiling.
    for k,(depth,tilt) in enumerate(((.125,7),(.175,-14),(.132,10))):
        chair(ob,np.array([7.8+1.18*k,20.84+.08*k,H+depth]),turn(180+tilt,tilt*.67,61-15*k))
    chair(ob,np.array([9.69,18.67,0]),turn(z=138))
    chair(ob,np.array([-4.45,12.87,0]),turn(z=-61))
    # The upper end of one cabinet passes through the ceiling. The second
    # is sunk at an angle into a partition. An office chair grows out of the column.
    filing(ob,np.array([10.07,36.77,H-.355]),turn(-13,21,51))
    filing(ob,np.array([7.63,33.63,1.24]),turn(12,-28,145))
    chair(ob,np.array([5.38,37.81,1.19]),turn(91,-19,12))
    # Preserve the lighting RNG sequence. All loose pages touch the carpet.
    for j in range(36):
        x,y=rng.uniform(4.5,11.6),rng.uniform(34.2,37.57)
        if j<19:
            rng.uniform(.23,2.4)
            rng.uniform(-57,57,2)
        spin=rng.uniform(-180,180)
        if j>=12:
            if x<5.72 and y<34.9:y=35.05
            box(ob,[x,y,.00084+.00018*(j%3)],[.212,.29,.0015],10,turn(z=spin))
    for j in range(6):
        box(ob,[rng.uniform(-1,1),rng.uniform(12,14),.0011+.00013*j],[.21,.273,.002],10,turn(z=rng.uniform(-150,150)))
    # Coloured, independently ballasted fluorescent panels. Cells without a panel can be vents.
    tiles=np.zeros((256,192,4),'f')
    lamps={}
    def panel(ix,iy,intensity=1.):
        if intensity>0: 
            f=rng.uniform(-1,1)
            rgb=np.array([1.,.91+.073*f,.64+.115*f])*intensity
            lamps[ix,iy]=np.array([ix*.61,(iy+1)*.61,H-.039,*rgb],dtype='f')
        else: rgb=np.zeros(3)
        tiles[iy+128,ix+96]=[*rgb,-1 if intensity<0 else 1]
    for ix in range(-18,60,6):
        for iy in range(-8,88,6):
            if rng.random()<.27:continue
            if abs(ix)<5 and iy>60 or ix==30 and 39<=iy<=58:continue
            panel(ix,iy,rng.uniform(.73,1.22) if rng.random()>.13 else 0.)
    for ix,iy,e in [(0,-2,1.13),(0,4,.86),(0,10,0),(0,16,1.08),(0,22,.21),(0,28,.93),(0,34,.99),(6,34,.43),(12,34,1.19),(18,34,.25),(24,34,1),(30,34,.59),(28,40,1.03),(28,46,.06),(28,52,.82),(28,58,.40),(24,58,.78),(18,58,.96),(12,58,1.12),(6,58,.08),(0,58,.69),(0,64,1.16),(0,70,.29),(0,76,.17)]:
        panel(ix,iy,e)
    # Keep only the latest ceiling layout
    for ix in range(-16,54,7):
        for iy in range(-12,88,8):
            if rng.random()<.4 and tiles[iy+128,ix+96,3]==0 and tiles[iy+127,ix+96,3]==0:panel(ix,iy,-1.)
    # Patches of light in the hall. Several whole banks have failed.
    for i in range(-54,55,6):
        for j in range(-104,-11,6):
            power=rng.uniform(.76,1.38) if rng.random()>.34 else 0
            if abs(i)<10 and -66<j<-46: power=1.52
            if -36<j<-20 and abs(i)<10:power=.06
            panel(i,j,power)
            if (i,j) in lamps:
                lamps[i,j][2]=Z-.039
                lamps[i,j][3:]*=1.28
    l=np.array([v for (ix,iy),v in lamps.items() if tiles[iy+128,ix+96,0]>0])
    near=np.zeros((64,64,20,2,4),np.float32)
    for j in range(64):
        for i in range(64):
            p=np.array([(i-28+.5)*2.4,(j-32+.5)*2.4])
            ids=((l[:,:2]-p)**2).sum(1).argsort()[:20]
            near[j,i,:,0,:3]=l[ids,:3]
            near[j,i,:,1,:3]=l[ids,3:]
    return ob,tiles,near
