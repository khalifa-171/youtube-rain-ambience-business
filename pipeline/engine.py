"""Seamless-loop rain renderer. Every motion is periodic over T, so last frame flows into first.
usage: engine.py scene W H seconds fps out.mp4 [--still t out.png]"""
import sys,json,subprocess,numpy as np,cv2
from multiprocessing import Pool
cv2.setNumThreads(1); f32=np.float32
def load(p,W,H): return cv2.resize(cv2.imread(p),(W,H),interpolation=cv2.INTER_CUBIC).astype(f32)/255
def blur(a,s): return cv2.GaussianBlur(a,(0,0),float(s))
def bigblur(a,s,k=4):
    h,w=a.shape[:2]; return cv2.resize(blur(cv2.resize(a,(w//k,h//k),interpolation=cv2.INTER_AREA),s/k),(w,h),interpolation=cv2.INTER_CUBIC)
def fbm(rng,W,H,oct=5,base=3):
    a=np.zeros((H,W),f32)
    for o in range(oct):
        n=base*2**o; g=rng.random((max(2,int(n*H/W))+1,n)).astype(f32); g=np.concatenate([g,g[:,:1]],1) # wraps in x
        a+=cv2.resize(g,(W,H),interpolation=cv2.INTER_CUBIC)/2**o
    a-=a.min(); return a/a.max()
class Rain:
    """falling streaks: sparse drop list, each with its own start time, wraps modulo T"""
    def __init__(s,rng,W,H,T,n_per_s,vel,length,bright,slant=.04,thick=1):
        s.__dict__.update(W=W,H=H,T=T,L=length*H,b=bright,sl=slant,th=thick); s.v=vel*H; s.dur=(1.25*H)/s.v; n=int(n_per_s*T)
        s.t0=rng.random(n)*T; s.x=rng.uniform(-.1,1.1,n)*W; s.a=rng.uniform(.3,1,n)*bright; s.k=rng.uniform(.8,1.2,n)
    def draw(s,buf,t):
        age=(t-s.t0)%s.T
        for i in np.nonzero(age<s.dur/s.k)[0]:
            y=age[i]*s.v*s.k[i]-.12*s.H; x=s.x[i]-s.sl*y
            cv2.line(buf,(int(x*8),int(y*8)),(int((x+s.sl*s.L)*8),int((y-s.L)*8)),float(s.a[i]),s.th,cv2.LINE_AA,3)
class Ripples:
    """expanding rings on a ground plane in perspective; returns slope field"""
    def __init__(s,rng,W,H,T,hor,n_per_s,cam_h=1.0,foc=1.2,life=1.1,speed=.33,zmax=16,amp=1.,xw=1.3):
        s.W,s.H,s.T,s.hor,s.life,s.sp,s.amp=W,H,T,hor,life,speed,amp; s.F=foc*H; s.ch=cam_h; n=int(n_per_s*T)
        s.t0=rng.random(n)*T; zmin=cam_h*s.F/(H-hor)*.95
        z=zmin*(zmax/zmin)**(rng.random(n)**.8); s.z=z; s.x=rng.uniform(-1,1,n)*z*W/2/s.F*xw; s.a=rng.uniform(.45,1.15,n)
        v=np.arange(H,dtype=f32)[:,None]; s.Z=(cam_h*s.F/np.maximum(v-hor,.5)).astype(f32); s.X=((np.arange(W,dtype=f32)[None]-W/2)*s.Z/s.F)
        s.cap=np.clip(3.2/s.Z,0,1)  # fade distant slopes: anti-alias
    def field(s,t,spl=None):
        sx=np.zeros((s.H,s.W),f32); sz=np.zeros_like(sx); age=(t-s.t0)%s.T
        for i in np.nonzero(age<s.life)[0]:
            a=age[i]; r=.02+s.sp*a; w=.035+.05*a; R=r+2.2*w; z,x=s.z[i],s.x[i]
            v0=int(s.hor+s.ch*s.F/(z+R)); v1=int(s.hor+s.ch*s.F/max(z-R,.05))+1; zn=max(z-R,.05)
            u0=int(s.W/2+min((x-R)*s.F/zn,(x-R)*s.F/(z+R))); u1=int(s.W/2+max((x+R)*s.F/zn,(x+R)*s.F/(z+R)))+1
            v0,v1,u0,u1=max(v0,int(s.hor)+1),min(v1,s.H),max(u0,0),min(u1,s.W)
            if v1<=v0 or u1<=u0: continue
            dx=s.X[v0:v1,u0:u1]-x; dz=s.Z[v0:v1]-z; d=np.sqrt(dx*dx+dz*dz)+1e-4; q=(d-r)/w
            g=s.a[i]*s.amp*(1-a/s.life)**1.5*np.exp(-q*q)*np.sin(q*4.2); sx[v0:v1,u0:u1]+=g*dx/d; sz[v0:v1,u0:u1]+=g*dz/d
            if spl is not None and a<.16:
                px=s.F/z; hh=.075*np.sin(np.pi*a/.16)*s.a[i]*px; uu=s.W/2+x*px; vv=s.hor+s.ch*px
                if hh>1.2: cv2.line(spl,(int(uu*8),int(vv*8)),(int(uu*8),int((vv-hh)*8)),float(.55*min(1,s.a[i])),max(1,int(px*.006)),cv2.LINE_AA,3)
                for k in (-1,1):
                    cv2.circle(spl,(int((uu+k*(.03+a*.35)*px)*8),int((vv-hh*(.9+.3*k*s.a[i]))*8)),int(max(.7,px*.0035)*8),float(.5*s.a[i]),-1,cv2.LINE_AA,3)
        return sx*s.cap,sz*s.cap
def swell(s,t,rng_seed,T,amp=.05,n=9):
    r=np.random.default_rng(rng_seed); sx=np.zeros((s.H,s.W),f32); sz=np.zeros_like(sx)
    for _ in range(n):
        k=r.uniform(2,9); th=r.uniform(0,6.28); w=2*np.pi*r.integers(max(1,int(.25*T)),max(2,int(.8*T)))/T; p=r.uniform(0,6.28)
        c=amp*np.cos(k*(np.cos(th)*s.X+np.sin(th)*s.Z)-w*t+p); sx+=c*np.cos(th); sz+=c*np.sin(th)
    return sx*s.cap,sz*s.cap
def grade(img,W,H,vig=.35,bloom=.25,thr=.55,seed=0):
    b=np.clip(img-thr,0,None); img=img+bloom*(bigblur(b,W*.012)+bigblur(b,W*.045,8)*1.2)
    y,x=np.mgrid[-1:1:H*1j,-1:1:W*1j].astype(f32); img=img*(1-vig*np.clip(x*x*.6+y*y*.6,0,1))[...,None]
    img=img+np.random.default_rng(seed).normal(0,.006,(H,W,1)).astype(f32) # fine grain: stops banding in dark gradients
    return (np.clip(img,0,1)*255).astype(np.uint8)
class Glass:
    """wet window: static beads (slowly born/merge) + runners that slide and leave trails; output refraction offsets"""
    def __init__(s,rng,W,H,T,n=1500,runners=26,scale=1.):
        s.W,s.H,s.T=W,H,T; u=min(W,H)/1080*scale
        s.x=rng.random(n)*W; s.y=rng.random(n)*H; s.r=(1.6+rng.pareto(2.1,n).clip(0,6)*2.6)*u; s.ph=rng.random(n)*T; s.asp=rng.uniform(1,1.3,n)
        m=runners; s.rx=rng.random(m)*W; s.r0=rng.random(m)*T; s.rd=rng.uniform(3.5,7,m).clip(0,T*.8); s.rr=rng.uniform(7,13,m)*u; s.wb=rng.uniform(0,6.28,(m,3)); s.ys=rng.uniform(-.1,.45,m)
        s.u=u; s.tr=[ [(q,rng.uniform(.18,.5),rng.uniform(-2,2)) for q in np.sort(rng.random(46))] for _ in range(m)]
    def path(s,i,q):  # stop-and-go slide
        p=q+.055*np.sin(q*19+s.wb[i,0])+.03*np.sin(q*37+s.wb[i,1]); y=(s.ys[i]+(1.15-s.ys[i])*p)*s.H
        return s.rx[i]+s.u*(9*np.sin(y/s.H*13+s.wb[i,1])+4*np.sin(y/s.H*41+s.wb[i,2])),y
    def dome(s,D,M,x,y,r,asp,a):
        R=int(r*asp)+2; x0,x1,y0,y1=max(int(x)-R,0),min(int(x)+R+1,s.W),max(int(y)-R,0),min(int(y)+R+1,s.H)
        if x1<=x0 or y1<=y0: return
        yy,xx=np.ogrid[y0:y1,x0:x1]; dx=(xx-x)/r; dy=(yy-y)/(r*asp); dy=dy*np.where(dy<0,.86,1.); d2=dx*dx+dy*dy
        m=np.clip((1-d2)*r*.5,0,1)*a; k=m>M[y0:y1,x0:x1]
        M[y0:y1,x0:x1][k]=m[k]; dd=D[y0:y1,x0:x1]; pw=.55+.45*d2
        dd[...,0][k]=np.broadcast_to(dx*pw,d2.shape)[k]; dd[...,1][k]=np.broadcast_to(dy*pw,d2.shape)[k]
    def frame(s,t):
        D=np.zeros((s.H,s.W,2),f32); M=np.zeros((s.H,s.W),f32); C=np.zeros((s.H,s.W),f32)
        for i in range(len(s.x)):
            q=((t-s.ph[i])%s.T)/s.T; a=min(1,q*14)*min(1,(1-q)*14); s.dome(D,M,s.x[i],s.y[i],s.r[i]*(.55+.45*min(1,q*2.5)),s.asp[i],a)
        for i in range(len(s.rx)):
            tt=(t-s.r0[i])%s.T; fade=1.
            q=tt/s.rd[i]; tail=s.T-s.rd[i]
            if q>1: fade=max(0,1-(tt-s.rd[i])/min(3.,tail)); q=1.
            if fade<=0: continue
            pts=np.array([s.path(i,z) for z in np.linspace(0,q,60)]); w=max(1,int(s.rr[i]*1.25))
            cv2.polylines(C,[(pts*8).astype(np.int32)],False,.9*fade,w,cv2.LINE_AA,3)
            for z,rk,jx in s.tr[i]:
                if z<q-.012: x,y=s.path(i,z); s.dome(D,M,x+jx,y,s.rr[i]*rk*(1 if fade==1 else fade**.5),1.15,fade)
            if q<1: x,y=s.path(i,q); s.dome(D,M,x,y,s.rr[i],1.45,1)
        return D,M,blur(C,1.5*s.u)
def wetglass(outside,D,M,C,W,H,u,fog=.10,tint=(.60,.50,.44)):
    base=bigblur(outside,14*u); clear=blur(outside,3.5*u); soft=base*(1-fog)+np.array(tint,f32)*fog*(.35+.65*base.mean(axis=2,keepdims=True)*2)
    img=soft*(1-C[...,None])+clear*C[...,None]
    gx,gy=np.meshgrid(np.arange(W,dtype=f32),np.arange(H,dtype=f32)); k=150*u
    ref=cv2.remap(clear,gx-D[...,0]*k,gy-D[...,1]*k*1.25,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT) # inverted lens image
    e=np.clip(D[...,0]**2+D[...,1]**2,0,1); shade=(1.28-.85*e**2)[...,None]; hl=np.clip(1-((D[...,0]+.38)**2+(D[...,1]+.42)**2)*22,0,1)[...,None]*.30
    return img*(1-M[...,None])+(ref*shade+hl*(.3+ref))*M[...,None]
class Impacts:
    """drops bursting on the outside of the pane: a splat that spreads, breaks into a ring and drains"""
    def __init__(s,rng,W,H,T,n_per_s,u):
        n=int(n_per_s*T); s.W,s.H,s.T,s.u=W,H,T,u; s.t0=rng.random(n)*T; s.x=rng.random(n)*W; s.y=rng.random(n)*H; s.r=rng.uniform(5,15,n)*u; s.k=rng.random((n,9))
    def draw(s,g,D,M,C,t):
        ring=np.zeros((s.H,s.W),f32); age=(t-s.t0)%s.T
        for i in np.nonzero(age<.55)[0]:
            a=age[i]; R=s.r[i]*(.35+1.5*(1-np.exp(-a/.05))); f=np.exp(-a/.045); x,y=s.x[i],s.y[i]+a*30*s.u
            cv2.circle(C,(int(x*8),int(y*8)),int(R*8),float(.95*(1-a/.55)),-1,cv2.LINE_AA,3)
            if f>.05: cv2.ellipse(ring,(int(x*8),int(y*8)),(int(R*8),int(R*8.6)),0,0,360,float(f*.75),max(1,int(3*s.u)),cv2.LINE_AA,3)
            if a<.4: # crown beads left around the rim
                for j,q in enumerate(s.k[i]):
                    th=j*.698+q; rr=R*(1.05+.5*q); g.dome(D,M,x+rr*np.cos(th),y+rr*np.sin(th),(1.4+2.6*q)*s.u,1.1,1-a/.4)
        return blur(ring,2.2*s.u)
def nightsky(rng,W,H): # storm cloud lit faintly from the town below, bare branches reaching over the roof
    y=np.linspace(0,1,H,dtype=f32)[:,None]; c=fbm(rng,W,H,5,3); v=.45+.75*c+.35*y; sky=v[...,None]*np.array((.30,.205,.145),f32); u=min(W,H)/1080
    sky+=(np.clip(c-.45,0,1)*y)[...,None]*np.array((.10,.13,.18),f32); br=np.zeros((H,W),f32)
    def grow(x,y,a,l,w,d):
        if d==0 or w<.5: return
        for _ in range(4):
            x2,y2=x+np.cos(a)*l/4,y+np.sin(a)*l/4; cv2.line(br,(int(x*8),int(y*8)),(int(x2*8),int(y2*8)),1.,max(1,int(w)),cv2.LINE_AA,3); x,y=x2,y2; a+=rng.normal(0,.13); w*=.94
        for k in range(rng.integers(2,4)): grow(x,y,a+rng.normal(0,.42),l*rng.uniform(.62,.86),w*rng.uniform(.5,.74),d-1)
    grow(-.02*W,H*1.02,-.95,.30*H,26*u,7); grow(1.03*W,H*.72,-2.55,.26*H,19*u,7); return sky.astype(f32),br
def bokeh(rng,W,H,n=70,hor=.62,sky=((.17,.085,.05),(.24,.13,.10))):
    y=np.linspace(0,1,H,dtype=f32)[:,None,None]; img=np.ones((H,W,3),f32)*(np.array(sky[0],f32)*(1-y)+np.array(sky[1],f32)*y); u=min(W,H)/1080
    for _ in range(16): # soft building masses
        x=rng.integers(-60,W); w=int(rng.integers(90,260)*u); h=int(H*rng.uniform(.25,.62)); img[H-h:,max(0,x):max(0,x+w)]*=rng.uniform(.45,.8)
    img=bigblur(img,16*u)
    cols=[(.25,.58,1),(.35,.72,1),(.2,.45,1),(.75,.85,1),(1,.72,.45),(.35,.25,1),(.45,.9,.4)]
    for i in range(n):
        lay=np.zeros((H,W),f32); r=rng.uniform(9,34)*u; cy=H*np.clip(rng.normal(hor,.13),.15,.98); cx=rng.random()*W
        cv2.circle(lay,(int(cx),int(cy)),int(r),1.,-1,cv2.LINE_AA); cv2.circle(lay,(int(cx),int(cy)),int(r),1.25,max(1,int(r*.08)),cv2.LINE_AA)
        x0,x1,y0,y1=int(max(0,cx-r-6)),int(min(W,cx+r+6)),int(max(0,cy-r-6)),int(min(H,cy+r+6)); img[y0:y1,x0:x1]+=blur(lay[y0:y1,x0:x1],1.6*u+.3)[...,None]*np.array(cols[rng.choice(7,p=[.3,.2,.14,.12,.12,.08,.04])],f32)*rng.uniform(.25,.85)
    return img
def pines(rng,W,H,hor):
    """misty layered pine ridges, drawn far to near"""
    y=np.linspace(0,1,H,dtype=f32)[:,None,None]; img=np.ones((H,W,3),f32)*(np.array((.58,.53,.48),f32)*(1-y)+np.array((.74,.70,.65),f32)*y); u=min(W,H)/1080
    img*=(.86+.22*fbm(rng,W,H,5,2))[...,None]
    for L in range(6):
        d=L/5; col=np.array((.60,.56,.52),f32)*(1-d)**1.1+np.array((.095,.088,.062),f32)*d; m=np.zeros((H,W),f32); xs=np.arange(-40,W+40)
        r=sum(np.sin(xs/W*f+rng.random()*6.28)*a for f,a in ((3,.5),(7,.3),(15,.12),(31,.05))); top=hor-H*(.30-.25*d)+r*H*.045*(1-.35*d)
        cv2.fillPoly(m,[np.concatenate([np.stack([xs,top],1),[[W+40,H],[-40,H]]]).astype(np.int32)],1.,cv2.LINE_AA)
        if L>=1:
            hh=(16+112*d**1.5)*u; x=-20.
            while x<W+20:
                b=np.interp(x,xs,top)+4*u; h=hh*rng.uniform(.55,1.35); wd=h*rng.uniform(.17,.25); k=int(max(5,h/(5*u))); pts=[(x,b-h)]
                for j in range(1,k+1): q=j/k; ww=wd*q**.8*rng.uniform(.75,1.2); pts+=[(x+ww,b-h+h*q*.98),(x+ww*.45,b-h+h*q*.955)]
                pts+=[(x,b)]
                for j in range(k,0,-1): q=j/k; ww=wd*q**.8*rng.uniform(.75,1.2); pts+=[(x-ww*.45,b-h+h*q*.955),(x-ww,b-h+h*q*.98)]
                cv2.fillPoly(m,[(np.array(pts)*8).astype(np.int32)],1.,cv2.LINE_AA,3); x+=wd*rng.uniform(.5,1.25)
        g=np.clip((np.arange(H)-(hor-H*.34*(1-d)-H*.02))/(H*.30),0,1)[:,None,None]*(.62-.42*d) # mist pools at each layer's foot
        c=col*(1-g)+np.array((.74,.71,.67),f32)*g; img=img*(1-m[...,None])+c*m[...,None]
        if L in (1,3): img=blur(img,1.4*u)
    return img.astype(f32)
class Scene:
    def __init__(s,name,W,H,T):
        s.n,s.W,s.H,s.T=name,W,H,T; s.u=min(W,H)/1080; rng=np.random.default_rng({'window':5,'lake':21,'city':9,'moon':3,'attic':14}[name]); s.rng=rng; P=(W<H)
        if name=='window':
            q='v' if P else 'h'; s.pl=load(f'plates/sill_{q}.png',W,H); s.m=blur(load(f'plates/sill_{q}_mask.png',W,H)[...,:1].squeeze(),.7)[...,None]
            s.bk=bokeh(rng,W,H,80 if P else 120,.55 if P else .5); s.g=Glass(rng,W,H,T,2700 if P else 3600,int((1.7 if P else 2.6)*T)); s.rain=Rain(rng,W,H,T,70,2.6,.05,.16)
            fl=s.pl.max(axis=2)*(1-s.m[...,0]); s.cand=np.unravel_index(np.argmax(blur(fl,4)),fl.shape); s.fog=fbm(rng,W,H,4,3)
        if name=='attic':
            q='attic_'+('v' if P else 'h'); s.pl=load(f'plates/{q}.png',W,H); s.m=blur(load(f'plates/{q}_mask.png',W,H)[...,:1].squeeze(),.7)[...,None]; J=json.load(open(f'plates/{q}.json'))
            co=np.array(J['corners'],f32)*np.array((W,H),f32); s.w=int(np.linalg.norm(co[1]-co[0])); s.h=int(s.w/J['aspect']); s.hom=cv2.getPerspectiveTransform(np.array([(0,0),(s.w,0),(s.w,s.h),(0,s.h)],f32),co.astype(f32)) # glass is drawn flat, then tilted into place
            w,h=s.w,s.h; s.gu=min(W,H)/1080; k=s.gu/(min(w,h)/1080); s.sky,s.br=nightsky(rng,w,h); s.g=Glass(rng,w,h,T,int(2300*w*h/1.2e6/s.gu**2),int((3.2 if P else 4.6)*T),k); s.imp=Impacts(rng,w,h,T,95 if P else 150,s.gu)
            s.gx,s.gy=np.meshgrid(np.arange(w,dtype=f32),np.arange(h,dtype=f32))
            f2=cv2.resize(fbm(rng,w,h//3,4,16),(w,h),interpolation=cv2.INTER_CUBIC); f2=blur(f2,3.5*s.gu); s.film=np.concatenate([f2,f2[::-1]]) # mirrored, so it tiles while it slides
        if name=='lake':
            s.hor=int(H*.50); im=pines(rng,W,H,s.hor); r=im[:s.hor][::-1]; k=H-s.hor; r=np.concatenate([r,r[-1:].repeat(max(0,k-len(r)),0)])[:k]
            s.pl=np.concatenate([im[:s.hor],r*(1-(1-np.exp(-np.arange(k,dtype=f32)/(H*.05)))[:,None,None]*np.array((.20,.20,.26),f32))]).astype(f32); s.rp=Ripples(rng,W,H,T,s.hor,95,1.0,1.15,1.25,.30,15,1.15)
            s.rain=Rain(rng,W,H,T,150,2.3,.055,.13); s.r2=Rain(rng,W,H,T,28,3.4,.10,.17,thick=2); f=np.zeros((H,W),f32); s.f1=fbm(rng,2*W,H,5,3); s.f2=fbm(rng,2*W,H,5,4)
            yy=np.arange(H,dtype=f32); s.band=(np.exp(-((yy-s.hor*.985)/(H*np.where(yy<s.hor,.085,.06)))**2)*.85+np.exp(-((yy-s.hor*.66)/(H*.07))**2)*.45)[:,None]
        if name=='city':
            q='city_'+('v' if P else 'h'); s.hor=int(H*(.5+.045 if P else .5+(2.6-1.15)/35*(26/36*W/H))); s.pl=load(f'plates/{q}.png',W,H); s.rp=Ripples(rng,W,H,T,s.hor,120,1.15,.667,.75,.34,13,1.0)
            s.rain=Rain(rng,W,H,T,190,2.8,.06,.20,.05); s.r2=Rain(rng,W,H,T,26,4,.12,.22,.05,2); s.fm=blur(load(f'plates/{q}_floor.png',W,H)[...,:1].squeeze(),.8)[...,None]; s.glow=bigblur(s.pl.max(axis=2),60*s.u,8); s.rough=fbm(rng,W,H,6,9)
        if name=='moon':
            s.hor=int(H*.56); y,x=np.mgrid[0:H,0:W].astype(f32); cx,cy,R=W*.5,H*.30,W*.17; d=np.sqrt((x-cx)**2+(y-cy)**2); t=fbm(rng,W,H,6,7)
            sky=np.ones((H,W,3),f32)*np.array((.085,.040,.022),f32)*(.7+1.0*np.clip(y/s.hor,0,1)[...,None]); disc=np.clip((R-d)/1.5,0,1); lim=np.sqrt(np.clip(1-(d/R)**2,0,1))**.45
            sky+=(disc*lim*(.62+.42*t))[...,None]*np.array((.62,.82,1.0),f32); sky+=(np.exp(-np.clip(d-R,0,None)/(W*.13))*.26)[...,None]*np.array((.75,.62,.60),f32)
            cl=np.clip(fbm(rng,W,H,6,3)*1.7-.75,0,1)*np.exp(-((y-H*.36)/(H*.09))**2); s.cl=cl; k=H-s.hor; r=sky[:s.hor][::-1][:k]
            s.pl=np.concatenate([sky[:s.hor],np.concatenate([r,r[-1:].repeat(max(0,k-len(r)),0)])*.92]); s.rp=Ripples(rng,W,H,T,s.hor,26,1.0,1.1,2.6,.26,9,1.5,1.0); s.rain=Rain(rng,W,H,T,26,1.15,.045,.55,0.,2)
        if name not in('window','attic'): s.gx,s.gy=np.meshgrid(np.arange(W,dtype=f32),np.arange(H,dtype=f32)); s.dep=np.clip((s.gy-s.hor)/(H-s.hor),0,1)
    def drift(s,F,t,v): # fog that travels but still loops: cross-fade two phases of the same field
        q=t/s.T; g=lambda p:F[:,int(p*v*s.W):int(p*v*s.W)+s.W]; w=.5-.5*np.cos(2*np.pi*q); a=g(q); b=g((q+.5)%1); return (a*w+b*(1-w))
    def water(s,t,k,sw,spl):
        a,b=s.rp.field(t,spl); c,d=swell(s.rp,t,4,s.T,sw); sx,sz=a+c,b+d; dep=.25+.75*s.dep
        my=s.gy+sz*k*s.H*dep; my=np.where(s.gy>s.hor,np.maximum(my,s.hor+1),s.gy); return cv2.remap(s.pl,s.gx+np.where(s.gy>s.hor,sx*k*.55*s.H*dep,0).astype(f32),my.astype(f32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT),sx,sz
    def frame(s,i,fps):
        t=i/fps; W,H,T=s.W,s.H,s.T; tau=2*np.pi*t/T; w=(s.gy>s.hor)[...,None] if s.n not in('window','attic') else None; spl=np.zeros((H,W),f32); st=np.zeros((H,W),f32)
        if s.n=='window':
            o=s.bk*(1+.05*np.sin(3*tau)); s.rain.draw(st,t); o=o+blur(st,1.5)[...,None]*np.array((.9,.8,.7),f32); D,M,C=s.g.frame(t); o=wetglass(o,D,M,C,W,H,s.u)
            fk=1+.05*np.sin(11*tau)+.04*np.sin(17*tau+1)+.03*np.sin(29*tau+2); cy,cx=s.cand; y,x=np.ogrid[0:H,0:W]; g=np.exp(-((x-cx)**2+(y-cy)**2)/(W*W*.05 if W<H else H*H*.06))[...,None].astype(f32)
            pl=s.pl*1.25*(1+(fk-1)*(.6+2*g)); im=o*s.m+pl*(1-s.m)+g*.075*fk*np.array((.22,.5,1),f32); return grade(im,W,H,.4,.35,.6,i)
        if s.n=='attic':
            w,h,u=s.w,s.h,s.gu; sway=(s.gy/h-1)*u*(7*np.sin(3*tau)+4*np.sin(5*tau+1)); br=cv2.remap(s.br,s.gx+sway.astype(f32),s.gy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
            o=s.sky*(1+.05*np.sin(2*tau))*(1-.86*blur(br,1.2*u)[...,None]); D,M,C=s.g.frame(t); ring=s.imp.draw(s.g,D,M,C,t); C=np.clip(blur(C,1.2*u),0,1)
            L=2*h; n=max(1,round(T*.16)); p=int((1-(n*t/T)%1)*L); F=np.concatenate([s.film,s.film[:h]])[p%L:p%L+h] # sheet of water sliding down the pane
            gx=cv2.Sobel(F,cv2.CV_32F,1,0,ksize=3); gy=cv2.Sobel(F,cv2.CV_32F,0,1,ksize=3); o=cv2.remap(o,s.gx+gx*95*u*u,s.gy+gy*150*u*u,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
            o=wetglass(o,D,M,C,w,h,u*.55,.05,(.30,.22,.16))*(1+np.clip(gx*2.2,-.10,.16))[...,None]; o=o+ring[...,None]*np.array((.34,.29,.25),f32)+(M*np.clip(D[...,1]-.35,0,1))[...,None]*np.array((.05,.11,.20),f32)
            o=cv2.warpPerspective(o,s.hom,(W,H),flags=cv2.INTER_AREA); fk=1+.012*np.sin(7*tau)+.008*np.sin(11*tau+1); return grade(o*s.m+s.pl*1.3*fk*(1-s.m),W,H,.35,.35,.62,i)
        if s.n=='lake':
            im,sx,sz=s.water(t,.16,.035,spl); im=im+w*(np.clip(sz*.55-sx*.2,-.16,.30))[...,None]*np.array((.8,.78,.74),f32); im=im*(1-w*(.30*s.dep[...,None]))+w*(np.exp(-s.dep*5.5)*(1-np.exp(-s.dep*22)))[...,None]*np.array((.17,.16,.145),f32)
            f=np.clip(s.drift(s.f1,t,.45)*1.5-.3,0,1)*s.band+.42*s.band*(.5+s.drift(s.f2,t,.8)); im=im*(1-f[...,None])+np.array((.66,.635,.60),f32)*f[...,None]
            s.rain.draw(st,t); s.r2.draw(st,t); im=im+(blur(st,.9)+blur(spl,.7)*1.1)[...,None]*np.array((.95,.93,.9),f32); im=np.clip((im-.5)*1.08+.485,.02,None); return grade(im,W,H,.42,.10,.75,i)
        if s.n=='city':
            base=s.pl; w=s.fm; im,sx,sz=s.water(t,.13,.022,spl); im=im*w+base*(1-w); ro=bigblur(im,1,2) if 0 else cv2.blur(im,(3,int(41*s.u)|1)); k=(.35+.5*s.rough)[...,None]*w; im=im*(1-k)+ro*k*1.05
            im=im*(1-w*(.22+.35*s.rough[...,None]*s.dep[...,None])); lit=(.10+1.1*s.glow); im=im+w*np.clip(sz*.5,0,.25)[...,None]*lit[...,None]*np.array((1,.85,.75),f32)
            s.rain.draw(st,t); s.r2.draw(st,t); im=im+((blur(st,.8)+blur(spl,.7))*lit)[...,None]*np.array((1,.92,.86),f32); im=im*np.array((1.16,1.0,.95),f32); return grade(im*1.08,W,H,.4,.45,.55,i)
        if s.n=='moon':
            im,sx,sz=s.water(t,.20,.030,spl); c=s.cl*(.75+.25*np.sin(tau)); im=np.where(w,im+np.clip(sz*.16-.02,0,.2)[...,None]*np.array((1,.75,.6),f32),im*(1-.75*c[...,None])+c[...,None]*np.array((.16,.09,.06),f32))
            s.rain.draw(st,t); g=np.exp(-((s.gx-W/2)/(W*.33))**2); im=im+((blur(st,1.1)*(.25+g)*.9*(s.gy<s.hor+H*.25)+blur(spl,.8)*1.6))[...,None]*np.array((1,.9,.8),f32); return grade(im,W,H,.35,.4,.5,i)
S=None
def init(n,W,H,T,fps): global S,FPS; S=Scene(n,W,H,T); FPS=fps
def job(i): return S.frame(i,FPS).tobytes()
if __name__=='__main__':
    n,W,H,T,fps,out=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),float(sys.argv[4]),int(sys.argv[5]),sys.argv[6]
    if out.endswith('.png'): init(n,W,H,T,fps); cv2.imwrite(out,S.frame(int(float(sys.argv[7])*fps),fps)); sys.exit()
    N=int(T*fps); crf=sys.argv[7] if len(sys.argv)>7 else '17'
    ff=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(fps),'-i','-','-c:v','libx264','-preset','medium','-crf',crf,'-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709','-g',str(fps*2),'-movflags','+faststart',out],stdin=subprocess.PIPE)
    with Pool(4,init,(n,W,H,T,fps)) as p:
        for b in p.imap(job,range(N),2): ff.stdin.write(b)
    ff.stdin.close(); ff.wait(); print(out,'done')
