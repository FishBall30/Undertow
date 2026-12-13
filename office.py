"""60 seconds of physical Foley, source/filter breathing, room IRs and magnetic noise."""
import numpy as np
from scipy import signal as sig
from scipy.io.wavfile import write
from scipy.ndimage import uniform_filter1d
from tracking import walkbeats,runsteps,rate
np.seterr(under='ignore')
R=48000
T=60
n=T*R
time=np.arange(n)/R
pi=np.pi
sin=np.sin
exp=np.exp
rng=np.random.default_rng(9231)
U=rng.uniform
def ramp(x,a,b):
    z=np.clip((x-a)/(b-a),0,1)
    return z*z*(3-2*z)
def env(x,a,b,c,d):
    return ramp(x,a,b)*ramp(x,d,c)
def grid(length):
    return np.arange(round(length*R))/R
def normal(x):
    return x/max(1e-7,np.sqrt(np.mean(x*x)))
def pink(x,l,h,n=2):
    return sig.sosfilt(sig.butter(n,[l,h],btype='bandpass',fs=R,output='sos'),x)
def band(x,l,h):
    return normal(pink(rng.normal(size=len(x)),l,h))
def reson(a,f,bw):
    return normal(sig.lfilter(*sig.iirpeak(f,f/bw,fs=R),a))
def phase(f):
    return (2*pi/R)*np.cumsum(f)
def rough(t,rate):
    return np.interp(t,np.arange(0,t[-1]+.3,1/rate),rng.normal(size=len(np.arange(0,t[-1]+.3,1/rate))))
def noiseosc(t,hz,width):
    return sin(phase(hz+width*rough(t,13)))
mix=np.zeros((n,2))
room=np.zeros(n)
far=np.zeros(n)
# Isolate shoe impacts along with their room responses. The AGC sidechain
# still sees the original full mix so the other sounds retain their levels.
RUNNER_DB=-6.0
PURSUER_DB=-4.5
steps=np.zeros((2,n,2))
early_steps=np.zeros(n)
distant_steps=np.zeros(n)
def play(x,when,level,pan=0,send=.27,other=False,footfall=False):
    j=int(round(when*R))
    i=max(0,-j)
    count=min(len(x)-i,n-max(j,0))
    if count<=0:return
    seg=slice(max(j,0),max(j,0)+count)
    v=x[i:i+count]*level
    mix[seg,0]+=v*(1-pan)**.5
    mix[seg,1]+=v*(1+pan)**.5
    (far if other else room)[seg]+=v*send
    if footfall:
        steps[int(other),seg,0]+=v*(1-pan)**.5
        steps[int(other),seg,1]+=v*(1+pan)**.5
        (distant_steps if other else early_steps)[seg]+=v*send
# Electromagnetic ballast and ventilation, the AC wavers as each lamp passes overhead.
power=np.ones(n)
cuts=[(12.7,18.13),(18.27,18.39),(18.64,18.83),(19.16,19.44),(19.87,20.03),(20.55,20.89),(21.54,21.74),(22.17,22.33),(40.01,40.23),(47.12,47.29),(55.02,60)]
for a,b in cuts:power*=1-.81*env(time,a,a+.038,b-.047,b)
power*=1-.58*env(time,24,26,35,36)
pressure=1+.21*sin(7.4*time)+.18*sin(3.27*time+.3)+.13*rough(time,4)
line=phase(59.984+.041*rough(time,3)+.017*sin(3.4*time))
buzz=.44*sin(line)+.83*sin(line*2)+.32*sin(line*4+.6)+.124*sin(line*6)+.041*sin(line*11)
buzz+=.077*sin(line*23)*(.25+.55*sin(2*line))+.052*band(time,400,3100)*(1+.75*sin(line*2))
play(buzz*power*pressure,0,.022,.03,.18)
play((.47+.53*power)*(.73*band(time,36,108)+.39*band(time,150,415)+.107*band(time,650,2800)),0,.016,0,.07)
for pan in [-.77,.77]:
    play(band(time,1550,9000)+.7*band(time,400,1400),0,.0028,pan,0)
    play(band(time,55,145)*(.5+.5*power),0,.005,pan,0)
# Shoe impacts. Weight transfer, toe compression, granular rubbing and fabric form distinct layers.
def foot(t0,pan,level,monster=0,skid=0):
    t=grid(.44)
    r=U(.87,1.14)*(1-.35*monster)
    f=U(74,105)*r+83*exp(-t/.009)
    thud=.85*sin(phase(f))+.51*sin(phase(f*1.408)+.82)
    thud+=.65*band(t,49,138)+.43*band(t,147,331)
    hit=thud*exp(-t/(.042+.032*monster))*ramp(t,0,.004)
    hit+=.49*band(t,287,1253)*exp(-t/.022)*ramp(t,0,.0015)
    toe=t-U(.022,.049)
    hit+=(.32*band(t,95,310)+.23*band(t,350,2100))*ramp(toe,0,.007)*exp(-toe/.026)
    grit=band(t,1520,6810)*(.62+.23*rough(t,173)+.15*band(t,40,305))
    hit+=grit*(.12*exp(-t/.024)*ramp(t,0,.004)+(.055+.13*skid)*env(t,.029,.056,.087+.029*skid,.159+.083*skid))
    if monster:
        hit+=.56*noiseosc(t,51,3)*exp(-t/.106)*ramp(t,0,.012)
        for k in range(3):
            u=t-.039*k-U(.008,.03)
            hit+=.21*band(t,620,2530)*ramp(u,0,.002)*exp(-u/.024)
    play(hit,t0,level,pan,.38 if not monster else .86,monster,footfall=True)
    rustlet=grid(.29)
    rub=band(rustlet,510,2145)*.45+.38*band(rustlet,172,690)+.23*band(rustlet,2400,4700)
    rub*=env(rustlet,0,.093,.125,.267)*np.clip(1+.24*rough(rustlet,65),.12,1.8)
    play(rub,t0-.132,.166*level,pan,.18)
for j,t in enumerate(walkbeats):
    foot(t,(-1)**j*.18,U(.063,.097) if t<35 else .18,0,int(t in (15.12,34.82)))
    if 7<t<15 or 19<t<24:
        u=grid(.17)
        wet=band(u,630,3430)*(.48+.3*rough(u,91))+.16*noiseosc(u,759,90)
        play(wet*env(u,0,.019,.055,.152),t+.042,.008,(-1)**j*.23,.4)
for j,t in enumerate(runsteps):
    foot(t,(-1)**j*U(.13,.22),U(.154,.202),0,int(any(abs(t-x)<.13 for x in [39.6,41.45,44.7,48.3,51.8,53.4])))
for j,at in enumerate([30.22,31.93,32.45,32.82,33.16,33.49,33.76,34,34.27,34.52,34.75,35,35.3,36.1,37.5,38.6,39.45,39.8,40.06,40.29,40.54,40.79,41.32,42.88,43.71,44.52,45.17,45.83,46.35,46.7,46.94,47.17,47.42,47.68,47.99,49.21,49.82,50.5,51.26,52.18,52.66,53.14,53.55,54.16,54.79,55.25,55.74,56.23,56.61,56.93,57.22,57.47,57.68,57.88]):
    vol=np.interp(at,[30,32,35,36,40,43,47.5,49,54,54.7,57,57.96],[.018,.036,.151,.046,.085,.022,.12,.03,.089,.064,.145,.27])
    foot(at,.24*sin(1.93*at)+.08*(-1)**j,vol,1)

# Agitated close-miked male breaths. A leaky glottal excitation with moving resonances.
def breath(at,dur,attack,vol,pitch,voicing=0.,gasp=False):
    t=grid(dur)
    u=t/dur
    strength=np.clip(1+.157*rough(t,31)+.065*rough(t,119),.31,1.61)
    if attack:
        amp=env(u,0,.235,.49,1)*(.49+.64*u+.14*sin(6*u))
        F=[(626,224),(1310,319),(2420,437),(3410,551)]
        weight=[.48,.69,.55,.21]
    else:
        amp=env(u,0,.095,.24,1.03)*(1.06-.58*u)
        F=[(548,195),(1048,268),(2354,370),(3220,560)]
        weight=[.88,.66,.38,.12]
    if gasp:amp=env(u,0,.097,.26,.92)*(.69+.33*sin(6.45*u))
    pitchcurve=pitch*(1-.205*u+.105*sin(5*u)+.034*rough(t,24)+.007*rough(t,165))
    if gasp:pitchcurve*=1+.19*sin(u*2.78)+.034*sin(u*33)
    theta=phase(pitchcurve)
    air=band(t,232,5555)
    # Unsteady source pulses, voicing drops in and out.
    source=normal(sum(sin(k*theta+(.16*k**1.42))*(k**-.68) for k in range(1,24)))
    source*=np.clip(.8+.48*rough(t,53),0,1.56)
    p=voicing*env(u,.047,.161,.46,.836)
    inp=air*(1+.11*sin(theta))+p*source
    sig0=.31*band(t,95,430)+.125*band(t,2600,7360)+.45*p*source
    for k,(fc,bw) in enumerate(F):
        fc*=U(.935,1.06)
        f1=reson(inp,fc*(.86 if not attack else 1.),bw)
        f2=reson(inp,fc*(1.13 if not attack else 1.18),bw*1.06)
        sig0+=weight[k]*((1-u)*f1+f2*u)
    sig0*=amp*strength
    sig0+=.26*band(t,49,176)*amp*(1.31-u)
    play(sig0,at,vol,U(-.145,.075),.15)
for at in [.18,4.13,7.75,11.32,18.15,20.72,23.26,26.57,30.27,32.95]:
    breath(at,.94,True,.009 if at<18 else .014,117,.03)
    breath(at+1.14,1.08,False,.012 if at<18 else .016,110,.13)
at=34.72
while at<53.47:
    d=U(.656,.981)
    k=np.interp(at,[34.72,37,41,45,47,49,53],[.69,.96,1.03,.84,1.08,1.21,1.28])
    breath(at,d*(.4+.055*sin(at*3.81)),True,.044*k,U(105,148),.096)
    breath(at+d*(.453+.042*sin(at*3.81)),d*.49,False,.054*k,U(102,146),U(.058,.208))
    at+=d
for at in [34.58,40.67,47.58,48.27,53.77,57.58]:breath(at,.41,False,.055,127,.165,True)
for at in [54.53,55.72,56.54]:breath(at,.59,True,.039,138,.128)
# A dry scrape where the file cabinet passes, and an improbably long metallic call.
def ring(when,dur,gain,pan):
    t=grid(dur)
    out=np.zeros_like(t)
    for i,f in enumerate([222,328,483,503,715,975,1120,1820,2591]):
        out+=sin(phase((f+5*rough(t,18))*U(.98,1.01))+U(0,6))*U(.32,.86)*exp(-t*(1.6+i*.36)/dur)
    play(out*env(t,0,.002,.39*dur,dur),when,gain,pan,.85,True)
ring(14.84,1.82,.014,.57)
t=grid(2.6)
play((.83*band(t,36,87)+.22*band(t,120,371))*exp(-t/.39)*ramp(t,0,.014),14.79,.136,.42,1.34,True)
for at,d in [(28.04,2.32),(33.48,1.38)]:
    t=grid(d)
    freq=358+83*env(t,0,.24,d-.17,d)+5*rough(t,19)+7*sin(t*117)
    osc=phase(freq)
    motor=.64*sin(osc)+.27*sin(osc*2)+.18*sin(osc*3)+.38*band(t,500,1940)
    play(motor*env(t,0,.055,d-.086,d)*(.82+.17*sin(2*pi*19*t)),at,.019,.21,.064)
    ring(at+d,.086,.013,.2)
ring(42.53,1.56,.022,-.44)
ring(49.85,1.47,.032,.48)
for at in [12.51,12.72,13.03,13.24,18.14,20.34,22.52,54.74,55.34]+[a for a,b in cuts]:
    t=grid(.14)
    click=(.78*band(t,215,739)+.46*band(t,2443,6008)+.58*noiseosc(t,1172,12))*exp(-t/.013)*ramp(t,0,.0013)
    play(click,at,.085 if at<17.5 else .137,U(-.52,.52),.55)
def call(at,dur,amount,key,pan):
    t=grid(dur)
    u=t/dur
    f=key*(.77+.38*sin(3.91*u)+.14*np.sin(11*u)+.042*rough(t,29)+.023*sin(t*147))
    a=phase(f)
    b=phase(.492*f+2.11*rough(t,21))
    e=band(t,174,3600)
    x=np.tanh((sin(a+.32*sin(b))+sin(2.03*a)+.56*sin(b)+.2*e)*2.26)*(.64+.37*sin(.26*b+.25*e))
    x=.62*reson(x,446,122)+.31*reson(x,1012,254)+.21*reson(x,1846,189)+.52*x
    x=.82*x+.31*sin(b)+.49*band(t,54,184)+.27*band(t,340,2160)
    x*=env(u,0,.15,.56,1)*np.clip(.82+.34*rough(t,18),.21,1.42)*(1-.47*env(u,.26,.33,.37,.43))
    play(x,at,amount,pan,1.29,True)
call(31.61,3.77,.042,143,.23)
call(33.02,2.45,.021,73,-.29)
call(39.41,1.97,.029,99,.36)
call(46.39,2.43,.038,126,-.19)
call(51.05,1.93,.027,121,.06)
call(57.14,.97,.096,149,.04)
t=grid(2.84)
screech=phase(1270+480*sin(1.41*t)+122*rough(t,15))
play(np.tanh(2.2*sin(screech+.18*band(t,700,2600)))*env(t,0,.61,1.89,2.84),32.32,.0065,.05,1.18,True)
for at,dur,vol in [(3.68,1.5,.009),(14.95,.97,.014),(35.02,.65,.043),(39.41,.6,.027),(40.58,.64,.036),(41.44,.59,.018),(44.48,.53,.025),(46.44,.52,.034),(47.84,.49,.048),(48.14,.64,.073),(51.96,.62,.028),(53.59,.58,.053),(54.06,.61,.106)]:
    t=grid(dur)
    play((band(t,42,127)+.39*band(t,170,709)+.14*band(t,929,3390))*env(t,0,.52*dur,.58*dur,dur),at,vol,.11,.17)
for at,vol in [(48.28,.153),(54.25,.54),(54.43,.227),(54.55,.082),(57.949,.37)]:
    t=grid(.37)
    play((.79*band(t,38,155)+.41*band(t,305,2174)+.244*band(t,3145,6650))*exp(-t/.068)*ramp(t,0,.0012),at,vol,-.17,.74)
    ring(at,.29,vol*.21,.14)
for at in [40.19,47.19,54.25,55.33,57.68]:
    t=grid(.29)
    play(band(t,730,6880)*exp(-t/.092),at,.034,.11,.01)
# Two brief ballast restrikes beyond the dead end
for at,dur in [(55.77,.22),(57.33,.42)]:
    t=grid(dur)
    snap=band(t,1280,4180)*exp(-t/.012)*ramp(t,0,.001)
    play(.07*snap+.022*(sin(748*t)+.42*sin(1513*t))*env(t,0,.016,dur-.052,dur),at,.7,-.23,.48)
# Hall-only late reflections beyond the direct sound
mask=env(time,22.8,25.4,35.22,36.45)
for ch in range(2):
    t=grid(4.1)
    ir=band(t,56,1650)*ramp(t,.057,.13)*exp(-t*1.99)
    ir/=np.linalg.norm(ir)
    mix[:,ch]+=sig.fftconvolve((room+far)*mask,ir)[:n]*.85
    for j,src in enumerate([early_steps,distant_steps]):steps[j,:,ch]+=sig.fftconvolve(src*mask,ir)[:n]*.85
# Composite impulse responses. Discrete early reflections precede frequency-dependent diffuse tails.
for ch in range(2):
    for stream,rt,pre,gain in [(room,.88,.012,.54),(far,1.81,.037,.63)]:
        t=grid(rt)
        ir=band(t,105,3164)*exp(-6.91*t/rt)+.4*band(t,39,562)*exp(-5.1*t/rt)
        ir*=ramp(t,pre,pre+.033)
        ir=ir/np.linalg.norm(ir)
        for j,p in enumerate([.003,.014,.021,.034,.056,.109]):
            ir[int((pre+p+U(-.0015,.0015))*R)]+=U(.14,.39)*(.87**j)
        mix[:,ch]+=sig.fftconvolve(stream,ir)[:n]*gain
        who=int(stream is far)
        steps[who,:,ch]+=sig.fftconvolve((early_steps,distant_steps)[who],ir)[:n]*gain
# Field recorder AGC and a momentary loss of RF
mix=pink(mix.T,32,10000,3).T
amp=np.sqrt(np.maximum(0,uniform_filter1d((mix**2).mean(axis=1),int(.162*R))))
gain=1.91/np.maximum(.63,(amp/.087)**.51)
for who,db in enumerate((RUNNER_DB,PURSUER_DB)):
    isolated=pink(steps[who].T,32,10000,3).T
    mix+=(10**(db/20)-1)*isolated
mix=np.tanh(gain[:,None]*mix)*.86
for ch in range(2):
    dropout=env(time,57.998,58.009,58.87,58.93)
    mix[:,ch]*=ramp(time,58.015,57.99)
    mix[:,ch]+=dropout*(.108*band(time,470,9366)+.047*band(time,38,231))
    mix[:,ch]*=ramp(time,0,.012)
print('peak',np.abs(mix).max(),'RMS dBFS',20*np.log10(np.mean(mix**2)**.5))
print('levels by second',np.round(10*np.log10(1e-14+np.mean(mix.reshape(T,-1)**2,axis=1)),2))
del steps, early_steps, distant_steps, isolated, gain, time, room, far, amp, buzz, power, pressure, mask, line, dropout
