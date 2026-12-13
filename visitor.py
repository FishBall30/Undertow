"""An unbalanced cable growth. Local Y points in the direction of flight."""
import numpy as np
from math import pi,sin,cos
from setbuild import tree,turn
from tracking import ss
def entity(t):
    none=np.zeros((1,6,4),'f'),np.array([0,0,-1],'f')
    if t<120 or t>=178:return none
    yaw=0
    u=(t-157.35)*1.10
    crawl=.5+.42*sin(t*5.6)
    lunge=0
    if t<123.13:
        yaw=180
        f=ss(120,120.68,t)
        root=[11.86-2.84*f+.19*sin(t*11),34.92-14.33*ss(120.35,123.14,t),.21]
        crawl=.23+.57*ss(120.4,121.68,t)
    elif 129.85<t<132.41:
        yaw=90
        root=[7.59-5.83*(t-129.89),1.12+.22*sin(9*t),.08]
    elif 141.56<t<144.88:
        yaw=180
        root=[-27.12+.29*sin(t*8.77),-11.34-5.21*(t-141.94),.08]
    elif 151<=t<155.67:
        d=ss(151.43,155.9,t)
        root=[.03+.953*sin(2.7*t)*d,-25.85+15.14*d,0]
        crawl=ss(151.22,152.8,t)*(.55+.36*sin(t*4.8))
    elif 2.26<u<4.21:root=[-2.59+2.78*ss(2.94,3.63,u),.91+4.61*(u-3),0]
    elif 9.63<u<12.22:root=[17.28+.30*sin(9.2*u),21.23+5.14*(u-10.4),0]
    elif t>174.05:
        root=[.10+.19*sin(10*t),35.33+1.45*(t-174.05)+1.5*ss(177.06,178.15,t),0]
        crawl=.17+.62*ss(176.46,177.77,t)
        lunge=ss(177.46,177.99,t)
    else:return none
    root=np.array(root)
    gen=np.random.default_rng(2741)
    jitter=gen.normal
    q=pi*(t*4.12+.163*sin(8*t))
    rattle=.5*sin(33*t)+.36*sin(48.72*t)+.25*cos(17.8*t)
    jerk=np.tanh(5*sin(t*4.4+.4*sin(t*23)))
    hip=np.array([.15*sin(q),-.18,1.34+.112*cos(q*2)-.32*crawl])
    shoulder=hip+np.array([.116*cos(q)-.12*jerk,.18+.49*crawl,.71-.44*crawl+.082*rattle])
    hinge=shoulder+[.112*jerk,.117,.241-.27*crawl]
    skull=hinge+[.17*jerk+.045*rattle,.23,.079+.085*sin(19*t)]
    records=[]
    def cord(a,b,r):records.append((a,b,r))
    def thread(a,b,r,k=4,noise=.02,sag=.0):
        v=a
        for j in range(1,k+1):
            u=j/k
            end=a+u*(b-a)+(jitter(0,noise,3)+[0,0,-sag])*sin(u*pi)
            cord(v,end,r*(1-u*.38));v=end
    thread(hip,shoulder,.066,6,.042)
    thread(shoulder,hinge,.054)
    thread(hinge,skull,.062)
    # A crushed elongated cage trailing loose wire, without a face or symmetrical features.
    across=np.array([.206,.071,.024+.076*jerk])
    for j in range(29):
        r=gen.uniform(.069,.175)
        a=np.array([.068*sin(j),cos(j)*r,sin(j)*r])
        thread(skull-across*.89+a*.87,skull+across+a*.98,.012+.041*gen.random()**3,4,.039,.039)
    for j in range(19):
        a=skull+across*gen.uniform(-1,1)+jitter(0,.057,3)
        b=a+[.063*sin(j+t*12),.092,-gen.uniform(.169,.591)]
        thread(a,b,.019,4,.018)
    # Tendons wrap an asymmetric rib cage, split open above the pelvis
    for j in range(33):
        start=hip+jitter(0,.071,3)
        end=shoulder+jitter(0,.126,3)
        mid=start+(end-start)*.66+jitter(0,.13,3)
        thread(start,mid,gen.uniform(.004,.028),5,.018)
        thread(mid,end,gen.uniform(.007,.033),4,.022)
    for j in range(18):
        start=shoulder+jitter(0,.11,3)
        bend=start+[.19*sin(j*12)+.29*cos(j*7+q*.34),-.32-.27*cos(j),.18+.25*sin(j*4)]
        end=bend+[.21*sin(j*4+t*5),-.32,-.69-.72*sin(1.21*j)]
        thread(start,bend,.009,4,.024)
        thread(bend,end,.009,6,.038,.071)
    # Asymmetric stilt gait. Alternate loading on the fore and rear pairs.
    for j in range(4):
        front=j>1
        k=(-1)**j
        a=q/(2*pi)+.5*(j%2)+(.38 if front else 0)
        u=(a+.5)%1-.5
        frac=ss(.15,.85,abs(u))
        lift=sin(pi*frac)
        dy=-2.29*(u-np.sign(u)*frac)
        dx=(.71 if front else .41)+.14*lift+.079*sin(t*7.5+j)
        end=np.array([k*dx,(.92 if front else -.62)+dy,.04+lift*(.46+.13*k)])
        start=(shoulder if front else hip)+np.array([k*(.215 if front else .076),0,.09*k*sin(q)])
        # trailing arm hooks up into the overhead darkness then slams back
        if j==2:
            reach=.79*ss(.22,.91,sin(6.29*t))
            end+=reach*np.array([.41,.65,1.03+.29*rattle])
        if front:end+=(np.array([k*.35,2.1,.72])-end)*lunge
        d=end-start
        tangent=np.array([.82*k,(-1 if front else 1),.17])
        tangent-=d*float(tangent@d)/(d@d)
        mid=start+.49*d+tangent/np.linalg.norm(tangent)*np.sqrt(max(.04,(1.16 if front else .904)**2-.25*(d@d)))
        joint=mid*.29+end*.71+np.array([.084*k,.095,.014])
        thread(shoulder if front else hip,start,.063)
        for v,w,b in [(start,mid,.044),(mid,joint,.033),(joint,end,.022)]:
            cord(v,w,b)
            for l in range(5):
                thread(v+jitter(0,b,3),w+jitter(0,b*.77,3),gen.uniform(.004,.019),4,.013,.011*l)
        for z in range(3):
            thread(end,end+[k*.076*(z-1),.19+.065*sin(z),-.024+z*.015],.011,3,.012)
    # Vectorized segment frames for a compact BVH of variable radius capsules.
    a,b,r=map(np.array,zip(*records))
    matrix=turn(-64*lunge,0,yaw)
    narrow=1-.27*(ss(152.86,151.46,t) if 151<=t<153 else ss(120.89,120,t) if t<121 else 0)
    matrix[:,0]*=narrow
    shift=root.copy()
    if lunge:
        shift+=(np.array([.051,44.46,.113])-shift-matrix@skull)*ss(177.64,177.978,t)
    a=a@matrix.T+shift;b=b@matrix.T+shift
    w=b-a
    length=np.maximum(1e-9,np.linalg.norm(w,axis=1))
    w/=length[:,None]
    v=np.cross(w,np.where((np.abs(w[:,0])<.84)[:,None],[1,0,0],[0,1,0]))
    v/=np.linalg.norm(v,axis=1)[:,None]
    axes=np.stack((v,np.cross(w,v),w),axis=2)
    sizes=np.stack([r,r,length*.5+r],axis=1)
    objs=list(zip((a+b)/2,sizes,[20]*len(a),axes,[0]*len(a)))
    return tree(objs),np.array([*root[:2],1],'f')

