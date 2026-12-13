"""Magnetic field recording. All synthesis is in the time domain except room convolution."""
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
from scipy.io.wavfile import write
from scipy import signal as sig
from scipy.ndimage import uniform_filter1d
from timeline import walk,route,ripples
import office as o
from office import R,env,ramp,normal,grid,phase,sin,pi,exp,band,reson,rough,pink,U
n=180*R
mix=np.zeros((n,2),np.float32)
bus=np.zeros((n,2),np.float32)
T=np.arange(n,dtype='f')/R
def at(t,a,v,pan=0,echo=.47):
    start=round(t*R)
    s=slice(start,start+len(a))
    y=v*a
    mix[s,0]+=y*np.sqrt(1-pan)
    mix[s,1]+=y*np.sqrt(1+pan)
    if echo:
        bus[s,0]+=y*echo*ramp(T[s],84,81)*ramp(T[s],44,47)
        bus[s,0]+=y*echo*ramp(T[s],98,101)*ramp(T[s],127,124)
        bus[s,1]+=y*echo*(1-ramp(T[s],84,81)*ramp(T[s],44,47)-ramp(T[s],98,101)*ramp(T[s],127,124))

# Room air, electric hum and the distant sound of water arriving before the stairwell.
def atmos():
    t=grid(130)
    pool=env(t,16,20,121,123)
    intro=env(t,0,1,128,130)
    line=phase(60.006+.036*rough(t,6))
    drone=(sin(line)+.45*sin(2*line)+.12*sin(5*line)+.063*sin(8*line))*(.82+.16*sin(t*4.8)+.074*rough(t,4.6))
    at(26,drone*intro*(1-.74*pool+.42*env(t,54,59,71,75)),.027,-.08,.19)
    for side in [-1,1]:
        t=grid(132)
        base=env(t,0,1,130,132)
        # flutter, slow compressor and ventilation fluctuations
        wind=.66*band(t,33,110)+.47*band(t,119,396)+.146*band(t,421,1310)
        at(26,wind*base*(.8+.14*sin(t*2.36)+.072*rough(t,3)),.016,side*.63,.15)
        at(26,band(t,1950,8750)*base,.0046,side*.85,0)
        flow=env(t,12,23,122,124)*(.78+.18*sin(t*1.33+side)+.14*rough(t,2.27))
        water=.57*band(t,427,1790)+.24*band(t,1540,5167)+.32*band(t,205,720)
        at(26,water*flow,.0107,side*.8,.8)
        belly=band(t,46,62)*.64+band(t,69,98)*.36+band(t,127,162)*.26
        at(26,belly*base*(.7+.51*sin(t*.449+1.2)+1.21*env(t,79,88,94,95)),.0146,side*.64,.14)
atmos()
print("room tone complete",flush=True)
def drips(start,pan,gain,echo=1.03,count=1):
    for j in range(count):
        t=grid(U(.059,.157))
        f=U(438,1483)
        ph=phase(f*(1+.37*ramp(t,0,.072)+.06*rough(t,79)))
        d=(.68*sin(ph)+.27*sin(1.61*ph)+.37*band(t,831,6162))*np.exp(-t*U(41,108))*ramp(t,0,.003)
        at(start+U(.006,.19)*(j>0),d,gain*(1 if j==0 else U(.16,.44)),pan,echo)
def splash(start,v,pan=.05,size=1):
    t=grid(.62*size)
    u=t/size
    gain=(1+.38*rough(t,114)+.13*rough(t,638))*env(u,0,.014,.052,.43)*exp(-4.6*u)
    x=(.62*band(t,213,841)+.51*band(t,799,3355)+.41*band(t,3151,8566))*gain
    x+=band(t,60,243)*env(u,0,.006,.043,.12)*.49
    at(start,x,v,pan,.81)
    for j in range(20):
        b=grid(.09)
        f=U(260,2632)/(size**.51)
        pulse=sin(phase(f*(1+2.91*b)))*exp(-b*U(61,139))*ramp(b,0,.0015)
        at(start+U(.019,.34)*size,pulse,U(.04,.27)*v,U(-.55,.55),1.04)
for t in np.arange(42,148,1.48):
    if U(0,1)>.26:drips(t+U(.01,1.23),U(-.75,.75),U(.009,.056),1.57,3)
for t,x,y,k in ripples[:5]:
    drips(t,.53 if x>0 else -.62,k*.62,1.67,4)
    if t>85:splash(t,.041,.41,1.22)
def breath(start,dur,inward,v,voice):
    t=grid(dur)
    u=t/dur
    f=U(108,142)*(1-.21*u+.077*sin(5.17*u)+.023*rough(t,44))
    p=phase(f)
    source=normal(sum(sin(j*p+j*.49)/j for j in range(1,15)))
    signal=band(t,220,4390)+source*voice*env(u,.04,.14,.4,.78)
    fc=U(.92,1.09)
    x=.3*band(t,81,527)+.1*band(t,3600,7200)
    for k,(a,b) in enumerate([(621,263),(1143,327),(2399,512)]):
        c=a*fc*(1.13 if inward else .98)
        x+=([.44,.64,.46] if inward else [.89,.58,.28])[k]*((1-u)*reson(signal,c,b)+u*reson(signal,c*1.18,b))
    amp=env(u,0,.24,.49,1)*(.73+.42*u) if inward else env(u,0,.094,.21,.97)*(1.16-.65*u)
    at(start,x*amp*(1+.23*rough(t,42)),v,U(-.19,.14),.135)
for i,a in enumerate([28.15,32.51,36.23,39.21,42.75,46.04,49.12,52.02,55.23,58.53,62.03,66.11,69.74,72.74,76.75,80.11,83.82,87.63,91.32,95.62,99.07,102.31,105.69,109.15,112.56,115.13]):
    k=U(.013,.019)
    breath(a,U(.61,.97),True,k,.044)
    breath(a+1.17,U(.72,1.21),False,k*1.18,.117)
for t in [119.98,122.33,124.77,131.41,143.66,148.15,151.44]:
    breath(t,.4,True,.078,.18)
t=121.16
while t<148.34:
    d=U(.679,.941)
    breath(t,d*.42,True,U(.049,.071),.064)
    breath(t+d*.46,d*.494,False,U(.058,.082),.18)
    t+=d
# Dry shoe, ceramic slab, the flooded gallery and rapid scuffs are separate layers.
def contact(start,vol,pan,stone=True,other=False):
    t=grid(.422)
    ph=phase(U(72,111)+74*exp(-t/.021))
    low=(.91*sin(ph)+.52*band(t,93,263)+.45*band(t,37,136))*exp(-t/.067)
    high=band(t,411,1663)*.61+band(t,1832,7193)*.32
    noise=high*(exp(-t/.017)+.55*env(t,.024,.036,.058,.096))
    if other:
        noise+=.53*band(t,151,406)*exp(-t/.057)
        low+=sin(phase(49+U(74,99)*exp(-t/.012)))*exp(-t/.107)
    x=low+noise*(1.11 if stone else .46)
    at(start,x*ramp(t,0,.003),vol,pan,1.29 if other else .66)
    if stone:
        t=grid(.067)
        click=band(t,770,3612)*.7+sin(phase(938+87*rough(t,76)))*.42
        at(start+.027,click*exp(-t/.011)*ramp(t,0,.0013),vol*.39,pan,.92)
    if other:return
    t=grid(.27)
    rub=(band(t,220,911)+.39*band(t,841,4207))*env(t,0,.061,.139,.26)*(.85+.26*rough(t,109))
    at(start-.112,rub,.192*vol,pan,.187)
for j,t in enumerate(walk):
    pan=.17*(-1)**j
    wet=82.12<t<100.48 or 124.7<t<127.57
    level=(.103 if t>121.7 else .054)*U(.77,1.05)
    contact(t,level*(.55 if wet else 1),pan,45<t<148)
    if wet:
        splash(t,.083 if t>120 else .051,pan,.88)
        splash(t+.166,.018,-pan,.49)
for a,b,span,amp in [(120.51,123.61,.233,.084),(123.76,129.23,.269,.048),(129.45,132.5,.231,.076),(132.74,140.46,.323,.041),(140.77,144.37,.239,.081),(144.61,148.5,.263,.047)]:
    for j,t in enumerate(np.arange(a,b,span)):
        contact(t+.018*sin(j*4),amp*U(.61,1.13)*(.39+.67*ramp(t,a,b)),.25*sin(j*4),True,True)
        if 126.1<t<128.6:splash(t,.059,.13,.68)
print("steps and breath complete",flush=True)
# Mechanical noises. Motor follows the focal ramps in timeline.py.
for a,d in [(37.03,2.54),(40.83,1.19),(105.87,1.81),(108.96,1.43),(116.36,2.22),(120.68,1.59)]:
    t=grid(d)
    ph=phase(353+99*env(t,0,.18,d-.18,d)+7*rough(t,33))
    at(a,env(t,0,.039,d-.059,d)*(.74*sin(ph)+.31*sin(2*ph)+.36*band(t,621,1996)),.019,.18,.13)
for a,d in [(33.61,2.71),(49.43,.41),(61.5,.69),(78.29,1.4),(88.37,2.41),(94.37,2.71),(107.26,2.92),(114.64,1.29)]:
    t=grid(d)
    x=sum(sin(phase(f+U(1,5)*rough(t,23)))*exp(-t*(1.6+i*.29)/d) for i,f in enumerate([97,158,343,519,721,995]))
    at(a,x*env(t,0,.008,.43*d,d),.013 if d<1.6 else .018,U(-.61,.61),1.37)
for a in [44.72,45.03,120.25,120.68,122.16,125.57,130.31,133.29,136.29,142.56,145.49,148.61,150.92,152.87,154.62]:
    t=grid(.17)
    at(a,(band(t,184,782)+.31*band(t,2520,7310))*ramp(t,0,.0016)*exp(-t/.035),.094,.07,.69)
# Torn tape. A rising inharmonic shriek is folded into a broken low throat sound.
for a,d,vol in [(120,3.53,.071),(124.88,1.81,.029),(129.83,2.63,.056),(135.99,1.26,.026),(141.66,2.69,.074),(146.56,2.11,.041)]:
    t=grid(d)
    u=t/d
    jitter=rough(t,39)
    f=U(87,145)*(.78+.44*sin(4.11*u)+.11*sin(t*7.59)+.051*jitter)
    ph=phase(f)
    air=band(t,90,2273)
    base=np.tanh(2.16*(.79*sin(ph)+.44*sin(.485*ph)+.29*sin(2.13*ph)+.57*air))
    out=.44*reson(base,484,127)+.33*reson(base,1181,221)+.19*reson(base,2321,301)+.52*base+.38*band(t,45,162)+.49*sin(.53*ph)
    out+=.137*reson(air,1642,132)*env(u,.12,.27,.44,.91)
    at(a,out*env(u,0,.125,.53,1)*np.clip(.82+.27*rough(t,21),.25,1.41),vol,.2*sin(a),1.14)
for a in [44.52,45,120.45,122.39,127.16,130.49,131.68,136.77,142.74,144.11,148.18,150.75]:
    t=grid(.49)
    x=band(t,53,159)*.74+band(t,176,561)*.57+.22*band(t,1160,4000)
    at(a,x*env(t,0,.18,.227,.47),U(.038,.061),.13,.074)
splash(148.57,.35,.03,1.72)
for j in range(11):splash(148.69+U(.01,.79),.042,U(-.76,.78),U(.43,1.1))
t=grid(2.64)
at(148.42,(band(t,42,147)+.17*band(t,289,761))*env(t,0,.19,.55,2.57),.086,0,0)
# Reflections in tile and long tails in the two atria.
for k,(length,rate) in enumerate([(5.2,1.32),(2.74,2.68)]):
    t=grid(length)
    for ch in range(2):
        ir=ramp(t,.029,.11)*(band(t,104,2278)*exp(-t*rate)+.31*band(t,47,466)*exp(-t*rate*.69))
        ir=ir/np.linalg.norm(ir)
        for delay in [.031,.058,.086,.122,.183,.27]:
            ir[round(R*(delay+U(-.006,.006)))]+=U(.11,.39)
        mix[:,ch]+=sig.oaconvolve(bus[:,k],ir.astype('f'))[:n]*(.936 if k==0 else .79)
del bus
print("reverb complete",flush=True)
mix=pink(mix.T,31,9900,3).T.astype('f')
peak=np.sqrt(np.maximum(0,uniform_filter1d((mix**2).mean(axis=1),int(.166*R))))
gain=np.minimum(2.11,1.48/np.maximum(.38,(peak/.061)**.49))
mix=.87*np.tanh(gain[:,None]*mix)
mix*=((1-.56*env(T,117,119.38,119.98,120.22))*(1-.69*env(T,149.27,150.48,150.78,151.44)))[:,None]
# Continuous audio through both reels. The early room and last sprint use the office acoustics.
f=60*R
mix[:f]+=o.mix*ramp(T[:f],28.5,26.6)[:,None]

mix[-f:]*=ramp(T[-f:],154.8,151.01)[:,None]
mix[-f:]+=o.mix*ramp(T[-f:],151.03,152.57)[:,None]
print("peak",np.max(np.abs(mix)), "rms",np.sqrt((mix**2).mean()),flush=True)
print("dB by second",np.round(10*np.log10(1e-14+(mix.reshape(180,-1)**2).mean(axis=1)),1))
write(str(ROOT/'field.wav'),R,np.int16(32767*np.clip(mix,-1,1)))

