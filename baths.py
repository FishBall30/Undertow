"""The cisterns. Water level is z=0. Dimensions in metres."""
import numpy as np
from math import pi,cos,sin,sqrt
from setbuild import box,rod,turn
def scene():
    ob=[]; lamps=[]
    def brick(x,y,z,w,d,h,m=1):box(ob,[x,y,z],[w,d,h],m)
    def slab(x1,x2,y1,y2,z,h=2):
        brick((x1+x2)*.5,(y1+y2)*.5,z-h*.5,x2-x1,y2-y1,h,2)
    def X(x,a,b,z=7.8,w=.4,base=-2.8):brick(x,(a+b)/2,(base+z)*.5,w,b-a,z-base)
    def Y(y,a,b,z=7.8,w=.4,base=-2.8):brick((a+b)/2,y,(base+z)*.5,b-a,w,z-base)
    def C(x,y,w,d,z=7.8,base=-2.8):X(x,y-d/2,y+d/2,z,w,base)
    def light(x,y,z,w,d,p,rgb=(.71,.91,1.0),bulb=14):
        brick(x,y,z,w,d,.058,bulb)
        lamps.append([x,y,z-.075,w,*[u*p for u in rgb],d])
    def roof(x1,x2,y1,y2,h):brick((x1+x2)/2,(y1+y2)/2,h+.16,x2-x1,y2-y1,.32,3)
    def well(x1,x2,y1,y2,h,a,b,c,d):
        roof(x1,a,y1,y2,h);roof(b,x2,y1,y2,h)
        roof(a,b,y1,c,h);roof(a,b,d,y2,h)
        X(a-.16,c,d,h+2,.32,h);X(b+.16,c,d,h+2,.32,h)
        Y(c-.16,a,b,h+2,.32,h);Y(d+.16,a,b,h+2,.32,h)
        light((a+b)/2,(c+d)/2,h+2,b-a,d-c,(b-a)*(d-c)*.73,(.86,.98,1.07),15)
        for xx in np.arange(a+.2,b,.98):brick(xx,(c+d)/2,h+1.82,.057,d-c,.19,16)
        for yy in np.arange(c+.1,d,2.0):brick((a+b)/2,yy,h+1.79,b-a,.057,.18,16)
    def arch(x,y,r,h,top,thick=.56,facing=0):
        # masonry above a semicircle with a segmented projecting tile lip
        def block(dx,z,w,H):
            if facing:brick(x,y+dx,z,thick,w,H)
            else:brick(x+dx,y,z,w,thick,H)
        block(0,(h+r+top)*.5,2*r,top-h-r)
        n=38
        for j in range(n):
            a=pi*(j+.5)/n
            lo=r*cos(pi*(j+1)/n);hi=r*cos(pi*j/n)
            p=r*max(sin(a),sin(j*pi/n),sin((j+1)*pi/n))
            block((lo+hi)*.5,h+(r+p)*.5-.03,hi-lo+.003,r-p+.061)
            xx=(r+.06)*cos(a)
            center=[x,y+xx,h+(r+.06)*sin(a)] if facing else [x+xx,y,h+(r+.06)*sin(a)]
            box(ob,center,[.159,thick+.066,pi*(r+.146)/n],18,turn(0,-a*180/pi,90*facing))
    def rail(a,b):rod(ob,a,b,.033,8)
    def ladder(x,y,sgn=1,base=.21):
        for yy in [y-.29,y+.29]:
            rail([x-.24*sgn,yy,base],[x-.24*sgn,yy,base+.48])
            last=[x-.24*sgn,yy,base+.48]
            for a in np.linspace(pi,0,14)[1:]:
                pt=[x+sgn*(.04+.28*cos(a)),yy,base+.48+.29*sin(a)]
                rail(last,pt);last=pt
            rail(last,[x+.32*sgn,yy,-1.51])
        for z in np.arange(-1.44,.16,.28):rail([x+.32*sgn,y-.29,z],[x+.32*sgn,y+.29,z])
    def buoy(x,y,z,az=0):
        def pt(a):
            return np.array([x,y,z])+turn(0,0,az)@np.array([.322*cos(a),0,.322*sin(a)])
        for j in range(52):rod(ob,pt(j*pi/26),pt((j+1.22)*pi/26),.078,19 if j%13<10 else 16)
        for a in [-.22,.22]:brick(x+a,y+.09,z+.2,.035,.18,.025,16)
    slab(-36,36,-59,54,-2.52,.26)
    # Partially flooded entrance stairs and dogleg from the tape break
    X(-1.44,-57,-42,4.74);X(1.44,-57,-42,4.74);Y(-57,-2,2,5)
    roof(-1.6,1.6,-57,-46,4.64);roof(-1.6,1.6,-46,-42,3.21)
    Y(-46,-1.6,1.6,4.67,.24,3.2)
    slab(-1.51,1.51,-57,-51.2,1.89)
    for j in range(12):slab(-1.44,1.44,-51.2+j*.33,-50.87+j*.33,1.89-.14*(j+1))
    rail([-1.14,-51.3,2.83],[-1.14,-47.26,1.12])
    for y,z in [(-51.3,2.83),(-47.26,1.12)]:rail([-1.14,y,z],[-1.14,y,z-.98])
    slab(-1.44,1.44,-47.24,-42,.21)
    light(0,-53,4.54,.17,1.2,.36,(1,.81,.45));light(0,-44,3.12,.19,1.19,.43)
    # First bath, an arcade and a skylit eastern nave
    Y(-42,-24,-1.32);Y(-42,1.32,29);Y(-42,-1.4,1.4,7.8,.5,3.18)
    Y(-13,-25,7.25);Y(-13,10.75,29);arch(9,-13,1.75,1.29,7.8)
    X(29,-42,-13);X(-25.12,-42,-13,7.8,.38,4.28)
    well(-25.1,3,-42,-13,7.8,-17,-10,-32,-20)
    well(3,30,-42,-13,7.8,5.5,13,-38,-27)
    slab(-1.4,1.4,-42,-16.2,.21,2.84)
    slab(-22,28.9,-16.2,-12.98,.21,2.83)
    slab(-22,-1.4,-42,-39.88,.21,2.84)
    slab(1.4,29,-42,-39.88,.21,2.84)
    for xx in [-19,-5,16]:
        for j in range(5):C(xx,-40+6*j,1.17,1.56)
        for j in range(4):arch(xx,-37+j*6,2.22,1.77,7.8,1.15,1)
    for xx in [-12,22]:
        for j in range(3):C(xx,-37.2+7.48*j,1.62,1.62)
    for j in range(21):slab(8.5,11.5,-16.2-(j+1)*.37,-16.2-j*.37,.23+j*.202,3+j*.202)
    ladder(1.4,-35.4);ladder(-1.4,-22.6,-1);buoy(5.7,-13.36,1.59)
    for x,y in [(-7,-37),(7,-17),(23,-24),(-19,-23)]:light(x,y,7.74,.46,2.32,1.21)
    # Mosaic channel
    X(7.25,-13,-.84,3.65);X(7.25,2.84,9,3.65);X(10.75,-13,9,3.65)
    roof(7.23,10.77,-13,9,3.65);slab(7.25,10.75,-13,9,-.168)
    for y in [-10.4,-4.7,2.93,6.72]:
        for x in ([10.47] if y==1 else [7.53,10.47]):C(x,y,.52,.57,3.65)
        arch(9,y,1.24,1.69,3.65,.58)
    for y,g in [(-10.8,.4),(-6.62,.71),(-1,.09),(5,.46)]:light(9,y,3.57,.22,1.37,g)
    # Olympic void under a narrow strip of sky
    X(-22,9,51,11.2);X(32,9,51,11.2);Y(51,-22,32,11.2)
    Y(9,-22,7.24,11.2);Y(9,10.76,32,11.2);Y(9,7.24,10.76,11.2,.41,3.58)
    well(-22,13,9,51,11.2,-6,1,14,39);well(13,32,9,51,11.2,16,20,17,32)
    slab(-22,32,9,11.85,.21,2.82);slab(7.2,10.8,11.85,51,.21,2.82)
    for x in [-18,-9,4,14,24]:
        for y in [14,24,34,44]:C(x,y,1.76,1.76,11.2)
    for y in [24,34,44]:
        for x in [6,12]:C(x,y,2.45,1.75,11.2)
        arch(9,y,1.78,2.6,11.2,1.69)
    # Paired diving platforms with unreachable ladder
    for x,y,r in [(-4,24,1),(-13,30,-1),(19,28,-1)]:
        C(x,y,1.41,1.76,7.5)
        for z in [3.58,7.55]:
            slab(x+min(-.7,r*4),x+max(.7,r*4),y-.98,y+.98,z,.36)
            for yy in [y-.9,y+.9]:
                rail([x,yy,z+.89],[x+2.79*r,yy,z+.89])
                for k in range(4):rail([x+k*.93*r,yy,z+.89],[x+k*.93*r,yy,z])
        for yy in [y-.3,y+.3]:rail([x-r*.99,yy,.03],[x-r*.99,yy,8.4])
        for z in np.arange(.2,8.4,.3):rail([x-r*.99,y-.3,z],[x-r*.99,y+.3,z])
    for j in range(32):slab(21,25,11.85+j*.39,12.24+j*.39,.42+.209*j,3.1+j*.209)
    ladder(7.2,14.33,-1);ladder(10.8,21.2)
    for y,p in [(22,1.19),(30,.26),(37,1.14),(47,.48)]:light(9,y,11.12,.64,3,2.1*p)
    # Back service route: split through a partially drained filtration bay
    roof(-29,7.32,-4,6,3.54)
    Y(-4,-25.1,7.31,3.56);Y(6,-29,7.31,3.56)
    X(-29,-4,6,3.56);X(7.27,-4,-.84,3.58);X(7.27,2.84,6,3.58)
    slab(-29,7.31,-.63,2.63,.08,2.9)
    for j in range(6):
        for y in [-1.53,3.53]:C(4.1-j*5.61,y,.91,1.68,3.55)
        if j!=3:light(4-j*5.61,1,3.46,1.16,.19,.55 if j<3 else .23,(1,.58,.36) if j>2 else (.73,1,.96))
    for z in [2.74,2.98,3.26]:rod(ob,[-28,3.37,z],[7,3.37,z],.092,19)
    # Return aisle with openings into the western bath
    X(-29,-53,-4,4.3);X(-25.1,-53,-39,4.3);X(-25.1,-17,-4,4.3);Y(-53,-29,-25,4.3)
    roof(-29,-25,-53,-4,4.3)
    slab(-29,-25.1,-39.5,-4,.08,2.83)
    for j in range(7):
        y=-5.6-j*6.22
        C(-28.67,y,.79,.82,4.3)
        if j!=4:light(-27,y,4.22,.18,1.45,.82 if j!=5 else .18,(1,.56,.29) if j<3 else (.61,.89,1))
    for j in range(4):
        y=-19.4-5.88*j
        C(-25.05,y,.82,1.07,4.3)
    l=np.array(lamps)
    near=np.zeros((64,64,20,2,4),np.float32)
    for j in range(64):
        for i in range(64):
            p=np.array([(i-28+.5)*2.4,(j-32+.5)*2.4])
            ids=((l[:,:2]-p)**2).sum(1).argsort()[:20]
            near[j,i]=l[ids].reshape(-1,2,4)
    return ob,np.zeros((1,4),'f'),near

