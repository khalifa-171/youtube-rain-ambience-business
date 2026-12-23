"""Original synthesized rain audio (no samples, no third-party rights). Output is a seamless loop.
usage: rain_audio.py out.wav seconds seed profile"""
import sys, numpy as np
from scipy.io import wavfile
SR=48000
P={ # bed level, low-pass-ish tilt, drops/s, drop freq range, drop level, thunder count per 60 s, rumble
 'window':dict(bed=.55,tilt=.75,rate=260,f=(900,5200),drop=.55,dec=(.002,.012),thunder=0,rumble=.10),
 'forest':dict(bed=.80,tilt=.55,rate=420,f=(1500,7500),drop=.38,dec=(.001,.007),thunder=0,rumble=.06),
 'roof':  dict(bed=.50,tilt=1.0,rate=520,f=(380,2600),drop=.70,dec=(.004,.022),thunder=1.2,rumble=.22),
 'roof_calm':dict(bed=.50,tilt=1.0,rate=520,f=(380,2600),drop=.70,dec=(.004,.022),thunder=0,rumble=.22), # roof without thunder, for sleep
 'street_calm':dict(bed=.65,tilt=.70,rate=300,f=(800,5600),drop=.50,dec=(.002,.012),thunder=0,rumble=.14), # street without thunder
 'lake':  dict(bed=.60,tilt=.65,rate=330,f=(700,4200),drop=.60,dec=(.003,.018),thunder=0,rumble=.08),
 'street':dict(bed=.65,tilt=.70,rate=300,f=(800,5600),drop=.50,dec=(.002,.012),thunder=.5,rumble=.18)}
def noise(n,rng,shape):
    # built in the frequency domain => perfectly periodic over n samples => loops with no seam
    f=np.fft.rfftfreq(n,1/SR); m=shape(np.maximum(f,1))
    return np.fft.irfft(m*np.exp(2j*np.pi*rng.random(len(f))),n)
norm=lambda x:x/np.sqrt((x**2).mean())
def make(sec,seed,prof):
    p=P[prof]; rng=np.random.default_rng(seed); n=int(sec*SR); t=np.arange(n)/n
    out=np.zeros((n,2))
    bed=lambda f:f**(-p['tilt'])/(1+(120/f)**4)/(1+(f/11000)**4)
    mid=norm(noise(n,rng,bed))
    # slow gusts, whole cycles only
    g=1+sum(.07*np.sin(2*np.pi*(k*t+rng.random())) for k in range(1,max(2,int(sec/7))+1) if k<9)
    for c in range(2): out[:,c]+=p['bed']*g*(.6*mid+.8*norm(noise(n,rng,bed)))
    low=lambda f:1/(1+(f/70)**4)/(1+(25/f)**4)
    r=norm(noise(n,rng,low)); out+=p['rumble']*r[:,None]
    d=np.zeros((n,2)); K=int(p['rate']*sec)
    fr=np.exp(rng.uniform(*np.log(p['f']),K)); dc=rng.uniform(*p['dec'],K); at=rng.integers(0,n,K)
    a=rng.pareto(2.6,K).clip(0,7)*.35+.08; pan=rng.uniform(.15,.85,K)
    for i in range(K):
        L=min(int(dc[i]*6*SR),n); tt=np.arange(L)/SR
        s=a[i]*np.sin(2*np.pi*fr[i]*(tt+.6*tt**2*8)+rng.random()*6)*np.exp(-tt/dc[i])
        s+=a[i]*.35*rng.standard_normal(L)*np.exp(-tt/(dc[i]*.35))
        ix=(at[i]+np.arange(L))%n     # wrap round the end: drops cross the seam
        d[ix,0]+=s*np.sqrt(1-pan[i]); d[ix,1]+=s*np.sqrt(pan[i])
    out+=p['drop']*g[:,None]*d/np.sqrt((d**2).mean())*.6
    for j in range(int(round(p['thunder']*sec/60)) if sec>=40 else 0):
        L=int(rng.uniform(9,14)*SR); tt=np.arange(L)/SR; e=np.zeros(L)
        for _ in range(7): o=rng.uniform(0,5); e+=rng.uniform(.3,1)*np.where(tt>o,(1-np.exp(-(tt-o).clip(0)/.25))*np.exp(-(tt-o).clip(0)/2.2),0)
        fade=np.clip((L/SR-tt)/2,0,1)
        s0=rng.integers(0,n); ix=(s0+np.arange(L))%n
        for c in range(2):
            b=norm(noise(L,rng,lambda f:f**-.9/(1+(f/170)**3)/(1+(28/f)**4))); out[ix,c]+=rng.uniform(.8,1.3)*b*e*fade
    out/=np.sqrt((out**2).mean()); out*=.11
    out=np.tanh(out*1.15)/1.15
    return out
if __name__=='__main__':
    o,s,seed,pr=sys.argv[1:5]; x=make(float(s),int(seed),pr)
    wavfile.write(o,SR,(x*32767).astype(np.int16))
    j=np.abs(x[0]-x[-1]).max(); ty=np.percentile(np.abs(np.diff(x,axis=0)),99)
    print(o,'peak %.2f seam-step %.4f typical p99 step %.4f'%(np.abs(x).max(),j,ty))
