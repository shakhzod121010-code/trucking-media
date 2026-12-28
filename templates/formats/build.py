# Multi-format Reel builder: python3 build.py spec.json CLIPS_DIR VOICE_DIR out.mp4 [preview]
# spec: {"style":"western|split|fruit|dog|blackout|...","voice":"af_bella","speed":1.0,"lines":[line,...]}
# line: {"say","gap","clips":[clip],"bot":[clip] (split screen: clips = top, bot = bottom),"big":[text,...],"tag":"small label","sfx":[["pop",0.0],...]}
# clip: {"id","t","cx":[a,b],"cy":0.5,"z":[1,1.05],"w":1,"g":1.0,"flip":0}   *word* = accent colour, {spoken|shown} = read one way, shown another
import sys, json, subprocess, re, os
import numpy as np, cv2, soundfile as sf
from scipy.signal import lfilter, butter, sosfilt, fftconvolve
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from kokoro_onnx import Kokoro
spec=json.load(open(sys.argv[1])); CL,VD,OUT=sys.argv[2:5]; PREV=len(sys.argv)>5
W,H,FPS,SR=1080,1920,30,48000; HERE=os.path.dirname(os.path.abspath(__file__))
def F(n,s):
    f=ImageFont.truetype(f"{HERE}/fonts/{n}.ttf",s)
    if n=="fredoka": f.set_variation_by_name("Bold")
    return f
# look per format: caption font/size/colours/place, grade, music
ST={
 "western": dict(font="rye",size=92,y=1330,fg=(255,244,214),hi=(255,176,32),stroke=(58,24,6),sw=12,up=0,big="rye",bigs=150,bigy=470,sat=1.18,con=1.08,tint=(1.06,1.0,.88),music="western"),
 "split":   dict(font="playfair-display",size=78,y=960,fg=(255,255,255),hi=(255,224,130),stroke=(0,0,0),sw=5,up=0,big="playfair-display",bigs=84,bigy=150,sat=1.05,con=1.04,tint=(1,1,1),music="uplift"),
 "fruit":   dict(font="baloo-2",size=104,y=1360,fg=(255,255,255),hi=(255,138,0),stroke=(40,60,20),sw=14,up=0,big="baloo-2",bigs=150,bigy=430,sat=1.3,con=1.05,tint=(1.03,1.01,.97),music="ukulele"),
 "dog":     dict(font="anton",size=80,y=1420,fg=(255,255,255),hi=(120,220,255),stroke=(24,30,60),sw=12,up=0,big="anton",bigs=100,bigy=360,sat=1.08,con=1.0,tint=(1.03,1.0,.96),music="lofi"),
 "blackout":dict(font="bebas-neue",size=124,y=1300,fg=(255,255,255),hi=(255,48,40),stroke=(0,0,0),sw=6,up=1,big="bebas-neue",bigs=300,bigy=420,sat=.42,con=1.2,tint=(.9,1.0,1.1),music="tense"),
 "honey":   dict(font="luckiest-guy",size=96,y=1360,fg=(255,255,255),hi=(255,206,0),stroke=(32,20,0),sw=13,up=1,big="luckiest-guy",bigs=190,bigy=430,sat=1.15,con=1.06,tint=(1.04,1.01,.93),music="gameshow"),
 "vhs":     dict(font="vt323",size=108,y=1350,fg=(255,255,255),hi=(255,230,70),stroke=(20,20,40),sw=7,up=0,big="vt323",bigs=150,bigy=420,sat=.9,con=.96,tint=(1.05,.99,.99),music="musicbox",frame="rec"),
 "menu":    dict(font="dm-serif",size=80,y=1370,fg=(250,240,214),hi=(236,190,90),stroke=(40,8,10),sw=8,up=0,big="great-vibes",bigs=170,bigy=420,sat=1.02,con=1.05,tint=(1.07,.99,.9),music="waltz",frame="gold"),
 "woods":   dict(font="fredoka",size=92,y=1370,fg=(255,249,224),hi=(255,205,60),stroke=(22,44,24),sw=12,up=0,big="fredoka",bigs=150,bigy=390,sat=1.12,con=1.05,tint=(1.03,1.02,.94),music="woods",frame="leaf",weight="Bold"),
 "archive": dict(font="special-elite",size=78,y=1350,fg=(248,236,208),hi=(255,196,80),stroke=(35,22,8),sw=9,up=0,big="special-elite",bigs=170,bigy=420,sat=.08,con=1.12,tint=(1.14,1.0,.76),music="rag",frame="film"),
}
S={**ST[spec["style"]],**spec.get("override",{})}
# ---------- voice
k=Kokoro(f"{VD}/kokoro-v1.0.onnx",f"{VD}/voices-v1.0.bin"); T=spec.get("lead",.2); voice=[]; caps=[]; scenes=[]
def trim(a): i=np.where(np.abs(a)>.012)[0]; return a[max(0,i[0]-600):i[-1]+1800]
for L in spec["lines"]:
    t0=T if scenes else 0
    for sent in re.split(r"(?<=[.!?])\s+",re.sub(r"\{([^|}]+)\|([^}]+)\}",lambda m:m[2].replace(" ","~")+"|"+m[1].replace(" ","_"),L["say"])):
        if not re.search("[A-Za-z0-9]",sent): continue
        toks=sent.split(); a,sr=k.create(" ".join(w.split("|")[-1].replace("_"," ") for w in toks).replace("*",""),voice=spec.get("voice","af_bella"),speed=L.get("speed",spec.get("speed",1.0)),lang="en-us")
        a=trim(a); n=int(len(a)*SR/sr); a=np.interp(np.linspace(0,len(a)-1,n),np.arange(len(a)),a); voice.append((T,a)); u=cs=T; ch=[]
        words=[w.split("|")[0].replace("~","\u00a0")+(w[-1] if "|" in w and w[-1] in ",.!?" else "") for w in toks]; cost=[len(t.split("|")[-1].strip("*.,!?"))+2+(4 if t[-1] in ",;" else 0) for t in toks]
        mx,mw=spec.get("chunk",[15,4])
        for i,w in enumerate(words):
            ch.append(w); u+=cost[i]/sum(cost)*n/SR
            if len(" ".join(ch).replace("*",""))>=mx or len(ch)==mw or w[-1] in ",.!?" or i==len(words)-1: caps.append([cs,u,ch]); ch=[]; cs=u
        T+=n/SR+L.get("sgap",.16)
    T+=L.get("gap",.2); scenes.append([t0,T,L])
DUR=T+spec.get("tail",1.0); scenes[-1][1]=DUR
for a,b in zip(caps,caps[1:]): a[1]=b[0] if b[0]-a[1]<.4 else a[1]+.25
caps[-1][1]=min(DUR,caps[-1][1]+.6)
print("duration",round(DUR,2)); [print(f"{a:5.2f}-{b:5.2f} {L['say'][:60]}") for a,b,L in scenes]
# ---------- sound
n=int(DUR*SR); vo=np.zeros(n); rng=np.random.default_rng(5)
for t,a in voice: i=int(t*SR); a=a[:n-i]; vo[i:i+len(a)]+=a
mu=np.zeros(n+6*SR); fx=np.zeros(n+3*SR); hz=lambda m:440*2**((m-69)/12); ar=lambda l:np.arange(int(l*SR))/SR
def put(b,t,s,v=1.0): i=int(t*SR); s=s[:max(0,len(b)-i)]; b[i:i+len(s)]+=v*s
def lp(x,f): return sosfilt(butter(2,f,"low",fs=SR,output="sos"),x)
def hp(x,f): return sosfilt(butter(2,f,"high",fs=SR,output="sos"),x)
def pluck(m,l=1.6,dec=.996,br=.5):
    N=int(SR/hz(m)); x=np.zeros(int(l*SR)); x[:N]=lp(rng.uniform(-1,1,N),2500+6000*br); a=np.zeros(N+2); a[0]=1; a[N]=a[N+1]=-dec*.5; y=lfilter([1],a,x); return y/np.abs(y).max()*np.minimum(1,(l-ar(l)[:len(x)])*20)
def kick(v=1): x=ar(.35); return np.sin(2*np.pi*(48*x+9*(1-np.exp(-x*28))))*np.exp(-x*11)
def snare(): x=ar(.2); return (.7*hp(rng.standard_normal(len(x)),1500)*np.exp(-x*24)+.4*np.sin(2*np.pi*185*x)*np.exp(-x*30))*.6
def hat(d=70): x=ar(.08); return hp(rng.standard_normal(len(x)),7000)*np.exp(-x*d)*.35
def pad(ms,l,v=.1,f=1400): x=ar(l); return lp(sum(np.sign(np.sin(2*np.pi*hz(m)*(1+d)*x+rng.random()*6))*.3+np.sin(2*np.pi*hz(m)*(1+d)*x) for m in ms for d in (-.002,.002)),f)*np.sin(np.pi*np.minimum(1,np.minimum(x/.5,(l-x)/.5))/2)*v/len(ms)
def ep(m,l=2.2): x=ar(l); f=hz(m); return np.sin(2*np.pi*f*x+1.1*np.exp(-x*3)*np.sin(2*np.pi*f*x*2))*np.exp(-x*1.5)*np.minimum(1,x*300)*np.minimum(1,(l-x)*8)
t=0;b=0; M=S["music"]
if M=="western":
    q=60/116; ch=[(43,[59,62,67]),(43,[59,62,67]),(48,[60,64,67]),(50,[57,62,66])]
    lick=[67,71,74,71,76,74,71,69]
    while t<DUR:
        r,c=ch[b%4]
        for j in range(4):
            if j%2==0: put(mu,t+j*q,pluck(r+(7 if j==2 else 0)-0,1.0,.994,.2),.8); put(mu,t+j*q,kick(),.55)
            else: [put(mu,t+j*q+.012*z,pluck(m,.5,.985,.8),.33) for z,m in enumerate(c)]; put(mu,t+j*q,hat(),.8)
            put(mu,t+(j+.5)*q,hat(110),.4)
        if b%2: [put(mu,t+z*q/2,pluck(lick[(z+b)%8]+(0 if b%4<2 else -2),.8,.992,.9),.3) for z in (0,1,2,3,5,6)]
        t+=4*q; b+=1
elif M=="ukulele":
    q=60/124; ch=[[67,72,76,79],[67,71,74,79],[69,72,76,81],[65,69,72,77]]
    mel=[84,None,83,79,None,79,81,83]
    while t<DUR:
        c=ch[b%4]
        for j,(o,v) in enumerate(((0,1),(1,.7),(1.5,.6),(2.5,.7),(3,.9),(3.5,.6))): [put(mu,t+o*q+.009*z,pluck(m,.45,.982,.9),.3*v) for z,m in enumerate(c if j%2==0 else c[::-1])]
        put(mu,t,kick(),.6); put(mu,t+2*q,kick(),.6); [put(mu,t+z*q,snare(),.35) for z in (1,3)]
        if b%4>1: [put(mu,t+z*q/2,(lambda x:np.sin(2*np.pi*hz(m)*x+.25*np.sin(2*np.pi*5.5*x))*np.exp(-x*3)*np.minimum(1,x*60))(ar(.4)),.16) for z,m in enumerate(mel) if m]
        t+=4*q; b+=1
elif M=="lofi":
    q=60/82; ch=[(41,[60,64,67,69]),(40,[59,62,67,71]),(38,[60,65,69,72]),(43,[59,65,69,71])]
    while t<DUR:
        r,c=ch[b%4]; [put(mu,t+.02*z,ep(m,3),.22) for z,m in enumerate(c)]; [put(mu,t+2.5*q+.015*z,ep(m,1.4),.12) for z,m in enumerate(c[1:])]
        put(mu,t,ep(r,2),.45); put(mu,t+1.75*q,ep(r,1),.35)
        for o in (0,1.75,2.5): put(mu,t+o*q,kick(),.7)
        for o in (1,3): put(mu,t+o*q+.012,snare(),.5)
        for z in range(8): put(mu,t+(z/2+(.07 if z%2 else 0))*q,hat(60),.35)
        t+=4*q; b+=1
    mu=lp(mu,5200)+.004*(rng.random(len(mu))>.9993)*rng.standard_normal(len(mu))*8
elif M=="uplift":
    q=60/96; ch=[(38,[62,66,69]),(45,[61,64,69]),(47,[62,66,71]),(43,[62,67,71])]
    while t<DUR:
        r,c=ch[b%4]; g=min(1,.35+t/DUR); put(mu,t,pad([m for m in c]+[r],4*q+.6,.55*g))
        for z in range(8): put(mu,t+z*q/2,ep([c[0],c[1],c[2],c[1]+12][z%4]+(12 if z in (2,6) else 0),1.2),.22*g)
        put(mu,t,ep(r,3),.35)
        if b>=2: [put(mu,t+z*q,kick(),.5*g) for z in (0,2)]; [put(mu,t+z*q/2,hat(),.2) for z in range(1,8,2)]
        if b>=4: [put(mu,t+z*q,snare(),.25) for z in (1,3)]
        t+=4*q; b+=1
elif M=="gameshow":
    q=60/128; ch=[(36,[60,64,67]),(41,[60,65,69]),(43,[59,62,67]),(36,[60,64,67])]
    mar=lambda m:(lambda x:(np.sin(2*np.pi*hz(m)*x)+.3*np.sin(2*np.pi*hz(m)*4*x)*np.exp(-x*30))*np.exp(-x*11)*np.minimum(1,x*500))(ar(.5))
    while t<DUR:
        r,c=ch[b%4]
        for j,o in enumerate((0,.5,1.5,2,2.75,3.5)): put(mu,t+o*q,mar(c[j%3]+12),.4)
        for z in range(4): put(mu,t+z*q,pluck(r+(7 if z%2 else 0),.6,.99,.3),.7); put(mu,t+(z+.5)*q,hat(90),.5)
        put(mu,t,kick(),.6); put(mu,t+2*q,kick(),.6); put(mu,t+3*q,snare(),.3)
        t+=4*q; b+=1
elif M=="musicbox":
    q=60/92; ch=[(48,[72,76,79,84]),(45,[69,72,76,81]),(41,[65,69,72,77]),(43,[67,71,74,79])]
    box=lambda m:(lambda x:(np.sin(2*np.pi*hz(m)*x)+.45*np.sin(2*np.pi*hz(m)*2.76*x)*np.exp(-x*9))*np.exp(-x*3.2)*np.minimum(1,x*800))(ar(1.4))
    while t<DUR:
        r,c=ch[b%4]
        for z,i_ in enumerate((0,1,2,3,2,1,2,1)): put(mu,t+z*q/2,box(c[i_]),.22 if z else .34)
        put(mu,t,pad([r+12,r+19,r+24],4*q+.5,.35,900))
        t+=4*q; b+=1
    mu+=.012*hp(rng.standard_normal(len(mu)),4000)
elif M=="waltz":
    q=60/138; ch=[(45,[60,64,69]),(38,[62,65,69]),(40,[59,62,68]),(45,[60,64,69])]; mel=[81,84,83,81,77,76,80,83,81,76,72,69]
    acc=lambda m,l: (lambda x:lp(sum(np.sign(np.sin(2*np.pi*hz(m)*(1+d)*x)) for d in (-.004,.004)),2600)*np.minimum(1,np.minimum(x*25,(l-x)*12))*(1+.12*np.sin(2*np.pi*6*x))*.3)(ar(l))
    while t<DUR:
        r,c=ch[b%4]; put(mu,t,pluck(r,1.0,.995,.3),.9)
        for o in (1,2): [put(mu,t+o*q,acc(m,q*.6),.2) for m in c]
        [put(mu,t+z*q,acc(mel[(b*3+z)%12],q*.95),.3) for z in range(3)]
        t+=3*q; b+=1
elif M=="rag":
    q=60/104; ch=[(36,[64,67,72]),(33,[64,69,72]),(38,[66,69,74]),(31,[65,67,71])]
    pn=lambda m,l=.6:(lambda x:sum(np.sin(2*np.pi*hz(m)*h*(1+.002*h)*x)/h**1.6 for h in (1,2,3,4))*np.exp(-x*6)*np.minimum(1,x*600)*np.minimum(1,(l-x)*20))(ar(l))
    mel=[76,79,81,79,None,84,81,79]
    while t<DUR:
        r,c=ch[b%4]
        for z in range(4):
            if z%2==0: put(mu,t+z*q,pn(r+12+(7 if z else 0),.8),.55)
            else: [put(mu,t+z*q,pn(m,.35),.22) for m in c]
        for z in range(8):
            m=mel[(z+b*3)%8]
            if m: put(mu,t+(z/2+(.09 if z%2 else 0))*q,pn(m+(b%4==2)*2),.3)
        t+=4*q; b+=1
    mu=hp(lp(mu,4200),140)+.01*(rng.random(len(mu))>.998)*rng.standard_normal(len(mu))*5
elif M=="woods":
    q=60/100; ch=[(43,[59,62,67]),(40,[59,64,67]),(48,[60,64,67]),(50,[57,62,66])]; mel=[79,None,83,86,84,None,81,None,79,81,83,None,74,None,None,None]
    wh=lambda m,l: (lambda x:np.sin(2*np.pi*hz(m)*x+.35*np.sin(2*np.pi*5.4*x))*np.minimum(1,np.minimum(x*14,(l-x)*9)))(ar(l))
    while t<DUR:
        r,c=ch[b%4]; put(mu,t,pluck(r,1.4,.995,.2),.8); put(mu,t+2*q,pluck(r+7,1.0,.994,.2),.6)
        for z,o in enumerate((.5,1,1.5,2.5,3,3.5)): put(mu,t+o*q,pluck(c[z%3]+12,.9,.993,.5),.28)
        for z in range(4):
            m=mel[(b%4)*4+z]
            if m: put(mu,t+z*q,wh(m,q*1.2),.14)
        if b%3==1: [put(mu,t+.9+z*.09,(lambda x:np.sin(2*np.pi*(3200*x+5000*x*x))*np.sin(np.pi*x/.07))(ar(.07)),.07) for z in range(3)]
        t+=4*q; b+=1
elif M=="tense":
    x=np.arange(len(mu))/SR; dr=lp(sum(np.sin(2*np.pi*f*x+np.sin(2*np.pi*.11*x)*2) for f in (41.2,41.6,61.9,82.6))+.8*rng.standard_normal(len(x))*(.5+.5*np.sin(2*np.pi*.07*x)),260); mu+=.5*dr/np.abs(dr).max()
    while t<DUR:
        put(mu,t,kick(),.8); put(mu,t+.23,kick(),.45)
        put(mu,t,(lambda x:np.sin(2*np.pi*2100*x)*np.exp(-x*220))(ar(.05)),.25); put(mu,t+.5,(lambda x:np.sin(2*np.pi*1600*x)*np.exp(-x*220))(ar(.05)),.2)
        if b%4==0: put(mu,t,pad([52,53+(b//4)%2*2,59],4,.35,900))
        t+=1.0; b+=1
ir=rng.standard_normal(int(1.6*SR))*np.exp(-ar(1.6)*4.2); wet=fftconvolve(mu,ir)[:len(mu)]; mu=mu/np.abs(mu).max()+.22*wet/np.abs(wet).max(); mu=mu[:n]/np.abs(mu[:n]).max()
def SFX(k_):
    x=ar(.9)
    if k_=="pop": x=ar(.12); return np.sin(2*np.pi*(420*x+1800*x*x*3))*np.exp(-x*34)*.8
    if k_=="ding": return sum(np.sin(2*np.pi*f*x)*np.exp(-x*d)*a for f,d,a in ((1318,5,.6),(2637,8,.3),(3951,12,.15)))*.6
    if k_=="cash": return np.concatenate([hp(rng.standard_normal(3000),3000)*np.linspace(1,0,3000)*.5,sum(np.sin(2*np.pi*f*x)*np.exp(-x*7) for f in (2093,2637,3136))*.22])
    if k_=="nope": x=ar(.38); return lp(np.sign(np.sin(2*np.pi*(196-60*x)*x)),1600)*np.minimum(1,(.38-x)*18)*.32
    if k_=="hit": x=ar(1.6); return np.sin(2*np.pi*(36*x+14*(1-np.exp(-x*14))))*np.exp(-x*2.6)+.25*lp(rng.standard_normal(len(x)),900)*np.exp(-x*7)
    if k_=="whoosh": x=np.linspace(-1,1,int(.55*SR)); return lp(rng.standard_normal(len(x)),3200)*np.exp(-(x*2.4)**2)*.7
    if k_=="scratch": x=ar(.35); return hp(rng.standard_normal(len(x)),900)*np.abs(np.sin(2*np.pi*(9-14*x)*x))*np.exp(-x*5)*.6
    if k_=="tick": x=ar(.12); return np.sin(2*np.pi*1500*x)*np.exp(-x*60)*.9+np.sin(2*np.pi*700*x)*np.exp(-x*40)*.5
    if k_=="buzz": x=ar(1.4); f=215+14*np.sin(2*np.pi*7*x); ph=2*np.pi*np.cumsum(f)/SR; return lp((np.sin(ph)+.6*np.sin(2*ph)+.4*np.sin(3*ph))*(1+.4*np.sin(2*np.pi*23*x)),2400)*np.sin(np.pi*x/1.4)*.3
    if k_=="bigHorn": x=ar(1.7); return lp(sum(np.sign(np.sin(2*np.pi*f*x)) for f in (155,185,233,311)),1800)*np.minimum(1,np.minimum(x*25,(1.7-x)*5))*(1-.9*((x>.62)&(x<.74)))*.34
    if k_=="horn": x=ar(1.0); return lp(sum(np.sign(np.sin(2*np.pi*f*x)) for f in (233,293,349)),1500)*np.minimum(1,np.minimum(x*18,(1-x)*7))*.16
    if k_=="chime": return sum(np.concatenate([np.zeros(int(z*.07*SR)),np.sin(2*np.pi*hz(m)*ar(.7))*np.exp(-ar(.7)*6),np.zeros(int((3-z)*.07*SR))])[:int(.9*SR)] for z,m in enumerate((79,83,86,91)))*.3
for a,b_,L in scenes:
    for nm,o in L.get("sfx",[]): put(fx,max(0,a+o),SFX(nm),.55)
env=np.convolve(np.abs(vo)[::48],np.ones(300)/300,"same"); env=np.clip(env/(env.max()*.25),0,1); env=np.interp(np.arange(n),np.arange(len(env))*48,np.convolve(env,np.ones(200)/200,"same"))
fade=np.minimum(1,(DUR-np.arange(n)/SR)/1.0); tag=str(os.getpid())
sf.write(f"/tmp/vo{tag}.wav",vo/np.abs(vo).max(),SR); sf.write(f"/tmp/bg{tag}.wav",(spec.get("mv",.42)*mu*(1-.55*env)+fx[:n])*fade,SR)
# ---------- picture
def lay(cl,a,b):
    ws=[c.get("w",1) for c in cl]; t=a; r=[]
    for c in cl: d=(b-a)*c.get("w",1)/sum(ws); r.append([t,t+d,c]); t+=d
    r[-1][1]=b; return r
class Clip:
    def __init__(s,c,dur,w,h):
        s.FH=h if c.get('fit') else 0; h=c.get('fit') or h; s.c,s.w,s.h=c,w,h; sw,sh=map(int,subprocess.check_output(["ffprobe","-v","error","-select_streams","v","-show_entries","stream=width,height","-of","csv=p=0",f"{CL}/{c['id']}.mp4"]).decode().strip().strip(",").split(",")[:2])
        z=max(1.0,max(c.get("z",[1,1.05]))); f=max(w/sw,h/sh)*min(z,1.6); s.ow,s.oh=int(np.ceil(sw*f/2)*2),int(np.ceil(sh*f/2)*2); s.zm=z
        s.p=subprocess.Popen(["ffmpeg","-loglevel","error","-ss",str(c["t"]),"-t",str(dur*c.get("sp",1)+.5),"-i",f"{CL}/{c['id']}.mp4","-vf",f"setpts=PTS/{c.get('sp',1)},fps={FPS},scale={s.ow}:{s.oh}:flags=bicubic"+(",hflip" if c.get("flip") else ""),"-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE); s.last=None; s.bad=0
    def frame(s,u):
        im=s.crop(u)
        if not s.FH: return im
        bg=cv2.resize(cv2.GaussianBlur(cv2.resize(im,(108,192)),(0,0),9),(s.w,s.FH)); bg=cv2.convertScaleAbs(bg,alpha=.62); y=(s.FH-s.h)//2; bg[y-6:y+s.h+6]=255; bg[y:y+s.h]=im; return bg   # 'fit': height of a framed picture over its own blur
    def crop(s,u):
        r=s.p.stdout.read(s.ow*s.oh*3)
        if len(r)==s.ow*s.oh*3: s.last=np.frombuffer(r,np.uint8).reshape(s.oh,s.ow,3)
        else: s.bad+=1
        c=s.c; z=c.get("z",[1,1.05]); z=z[0]+(z[1]-z[0])*u; cx=c.get("cx",[.5,.5]); cx=cx[0]+(cx[-1]-cx[0])*u; f=min(z,s.zm)/s.zm; cw,ch=s.w/f,s.h/f
        cw,ch=min(cw,s.ow),min(ch,s.oh); k_=min(cw/s.w,ch/s.h); cw,ch=s.w*k_,s.h*k_
        X=np.clip(cx*s.ow,cw/2,s.ow-cw/2)-cw/2; Y=np.clip(c.get("cy",.5)*s.oh,ch/2,s.oh-ch/2)-ch/2
        im=cv2.warpAffine(s.last,np.float32([[1/k_,0,-X/k_],[0,1/k_,-Y/k_]]),(s.w,s.h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        g=c.get("g",1); return im if g==1 else cv2.LUT(im,(255*(np.arange(256)/255)**(1/g)).astype(np.uint8))
x=np.arange(256)/255; con=S["con"]; cur=np.clip((x-.5)*con+.5+.04*np.sin(2*np.pi*(x-.5))*(con-1)*4,0,1)
lut=np.stack([np.clip(cur*q*255,0,255) for q in S["tint"]],1).astype(np.uint8)[None]; sa=S["sat"]; wt=np.array([.299,.587,.114]); mat=((1-sa)*np.tile(wt,(3,1))+sa*np.eye(3)).astype(np.float32)
vy,vx=np.mgrid[0:H,0:W].astype(np.float32); vig=(255*(1-(.45 if S["music"]=="tense" else .2)*np.clip(((vx-W/2)/(W*.8))**2+((vy-H/2)/(H*.62))**2-.2,0,1))).astype(np.uint8); vig=cv2.merge([vig]*3)
def over(im,L_,x0,y0,al=1.0):
    h,w=L_.shape[:2]; X0,Y0=max(0,x0),max(0,y0); X1,Y1=min(W,x0+w),min(H,y0+h)
    if X1<=X0 or Y1<=Y0: return
    q=L_[Y0-y0:Y1-y0,X0-x0:X1-x0]; a=(q[...,3:].astype(np.uint16)*int(al*256))>>8; r=im[Y0:Y1,X0:X1]; r[:]=((r*(255-a)+q[...,:3]*a)//255).astype(np.uint8)
def text(lines,fn,sz,fg,hi,stroke,sw,up=0,maxw=960,ls=1.12,shadow=1):
    f=F(fn,sz); sp=f.getlength(" ")*1.05; L2=[]
    for ws in lines:
        cur=[]
        for w in ws:
            acc="*" in w; w=w.replace("*",""); w=w.upper() if up else w
            if cur and sum(f.getlength(q)+sp for q,_ in cur)+f.getlength(w)>maxw: L2.append(cur); cur=[]
            cur.append((w,acc))
        L2.append(cur)
    lh=int(sz*ls); wd=int(max(sum(f.getlength(q) for q,_ in l)+sp*(len(l)-1) for l in L2))+2*sw+60; im=Image.new("RGBA",(wd,lh*len(L2)+2*sw+60),(0,0,0,0)); d=ImageDraw.Draw(im); sh=Image.new("L",im.size,0); ds=ImageDraw.Draw(sh)
    for j,l in enumerate(L2):
        X=(wd-sum(f.getlength(q) for q,_ in l)-sp*(len(l)-1))/2; Y=30+sw+lh*(j+.5)
        for q,_ in l: ds.text((X,Y+6),q,font=f,fill=200,anchor="lm",stroke_width=sw); d.text((X,Y),q,font=f,fill=stroke,anchor="lm",stroke_width=sw,stroke_fill=stroke); X+=f.getlength(q)+sp
        X=(wd-sum(f.getlength(q) for q,_ in l)-sp*(len(l)-1))/2
        for q,a in l: d.text((X,Y),q,font=f,fill=hi if a else fg,anchor="lm"); X+=f.getlength(q)+sp
    if shadow: b=Image.new("RGBA",im.size,(0,0,0,0)); b.putalpha(sh.filter(ImageFilter.GaussianBlur(9))); im=Image.alpha_composite(b,im)
    return np.asarray(im)
capL=[(a,b,text([ws],S["font"],S["size"],S["fg"],S["hi"],S["stroke"],S["sw"],S["up"])) for a,b,ws in caps]
def pill(s,sz=34,fn="baloo-2",bg=(0,0,0,130),fg=(255,255,255)):
    f=F(fn,sz); w=int(f.getlength(s))+44; h=int(sz*1.7); im=Image.new("RGBA",(w,h),(0,0,0,0)); d=ImageDraw.Draw(im); d.rounded_rectangle((0,0,w-1,h-1),h//2,fill=bg); d.text((w/2,h/2),s,font=f,fill=fg+(255,),anchor="mm"); return np.asarray(im)
handle=pill("@trucking_news_today",32); 
ev=[]
for a,b,L in scenes:
    top=lay(L["clips"],a,b); bot=lay(L["bot"],a,b) if "bot" in L else None
    ev.append((a,b,L,top,bot,text([l.split() for l in L["big"]],S["big"],L.get("bigs",S["bigs"]),S["fg"],S["hi"],S["stroke"],S["sw"],S["up"],1000,1.0) if L.get("big") else None,pill(L["tag"],34) if L.get("tag") else None))
def road_sign(kind,s):   # "green" guide sign with text, "tread" = yellow diamond with a strip of blown tread
    if kind=="green":
        f=ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf",104); L_=s.split("|"); w=int(max(f.getlength(q) for q in L_))+130; h=130*len(L_)+90; im=Image.new("RGBA",(w,h),(0,0,0,0)); d=ImageDraw.Draw(im)
        d.rounded_rectangle((0,0,w-1,h-1),44,fill=(255,255,255,255)); d.rounded_rectangle((9,9,w-10,h-10),36,fill=(0,104,56,255)); [d.text((w/2,45+130*(i+.5)),q,font=f,fill="white",anchor="mm") for i,q in enumerate(L_)]
        return np.asarray(im)
    im=Image.new("RGBA",(1600,1600),(0,0,0,0)); d=ImageDraw.Draw(im); sq=Image.new("RGBA",(1120,1120),(0,0,0,0)); q=ImageDraw.Draw(sq); q.rounded_rectangle((0,0,1119,1119),110,fill=(20,20,20,255)); q.rounded_rectangle((22,22,1097,1097),92,fill=(255,200,0,255)); sq=sq.rotate(45,expand=True,resample=Image.BICUBIC); im.paste(sq,((1600-sq.width)//2,(1600-sq.height)//2),sq); d=ImageDraw.Draw(im)
    n_=60; top_=[]; bt=[]
    for i in range(n_+1):
        u=i/n_; X=330+940*u; Y=800-150*np.sin(np.pi*u)+60*np.sin(3*np.pi*u); j=26*((i%2)*2-1); top_.append((X,Y-85+j*.5)); bt.append((X,Y+85+(j if i not in (0,n_) else 70)))
    d.polygon(top_+bt[::-1],fill=(20,20,20,255))
    for i in range(3,n_-2,5): x0,y0=top_[i]; x1,y1=bt[i]; d.line((x0+14,y0+34,x1-14,(y0+y1)/2),fill=(255,200,0,255),width=13); d.line((x1-14,(y0+y1)/2+12,x0+14,y1-34),fill=(255,200,0,255),width=13)
    return np.asarray(im.resize((560,560),Image.LANCZOS))
signs={i:road_sign(*L["sign"]) for i,(_,_,L) in enumerate(scenes) if L.get("sign")}
labs={i:[pill(q,46,"playfair-display",(255,255,255,235),(20,20,20)) for q in L["lab"]] for i,(_,_,L) in enumerate(scenes) if "bot" in L}
def frame_overlay(kind):
    if not kind: return None
    im=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    if kind=="rec":
        f=F("vt323",70); d.ellipse((62,132,100,170),fill=(235,40,40,255)); d.text((118,151),"REC",font=f,fill="white",anchor="lm",stroke_width=4,stroke_fill="black")
        for x0,y0,dx,dy in ((40,90,1,1),(W-40,90,-1,1),(40,H-90,1,-1),(W-40,H-90,-1,-1)): d.line((x0,y0,x0+dx*110,y0),fill=(255,255,255,210),width=7); d.line((x0,y0,x0,y0+dy*110),fill=(255,255,255,210),width=7)
    elif kind=="gold":
        d.rectangle((34,34,W-35,H-35),outline=(214,172,84,255),width=8); d.rectangle((54,54,W-55,H-55),outline=(214,172,84,255),width=3)
    elif kind=="leaf":
        d.rounded_rectangle((26,26,W-27,H-27),70,outline=(46,98,52,255),width=22); d.rounded_rectangle((50,50,W-51,H-51),50,outline=(255,205,60,255),width=6)
    elif kind=="film":
        d.rounded_rectangle((-60,-60,W+59,H+59),130,outline=(18,12,6,255),width=92)
    return np.asarray(im)
FRAME=frame_overlay(S.get("frame")); SCAN=(1-.13*(((np.arange(H)//4)%2))).astype(np.float32)[:,None,None]
N=int(DUR*FPS); enc=None
if not PREV: enc=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",f"/tmp/vo{tag}.wav","-i",f"/tmp/bg{tag}.wav","-filter_complex",
 "[1:a]highpass=f=80,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1:g=2,acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=1.6[v];[2:a]volume=0.8[b];[v][b]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5[a]",
 "-map","0:v","-map","[a]","-c:v","libx264","-preset","veryfast","-crf","21","-maxrate","8M","-bufsize","16M","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-ar","48000","-movflags","+faststart","-t",f"{DUR:.3f}",OUT],stdin=subprocess.PIPE)
act={}
def layer(shots,t,key,w,h):
    s=next((i for i,(a,b,_) in enumerate(shots) if t<b),len(shots)-1); a,b,c=shots[s]; kk=(key,s)
    if act.get(key,(None,))[0]!=kk:
        o=act.get(key); 
        if o: o[1].p.kill(); o[1].bad>2 and print("WARNING clip too short",o[1].c["id"],o[1].bad)
        act[key]=(kk,Clip(c,b-a,w,h))
    return act[key][1].frame(min(1,(t-a)/(b-a))),t-a
for i in range(N):
    t=(i+.5)/FPS; e=next((e for e in ev if t<e[1]),ev[-1]); a,b,L,top,bot,big,tagp=e; ei=ev.index(e)
    if bot:
        im=np.empty((H,W,3),np.uint8); im[:956],_=layer(top,t,("t",ei),W,956); im[964:],_=layer(bot,t,("b",ei),W,956); im[956:964]=255; ts=t-a
    else: im,ts=layer(top,t,("t",ei),W,H); im=im.copy()
    for q in [q for q in act if q[1]<ei]: act[q][1].p.kill(); act[q][1].bad>2 and print("WARNING clip too short",act[q][1].c["id"],act[q][1].bad); del act[q]
    im=im if L.get("raw") else cv2.LUT(cv2.transform(im,mat),lut); im=cv2.multiply(im,vig,scale=1/255)
    if ts<.1 and i>3 and not L.get("noflash") and S["music"] in("ukulele","western","tense","gameshow"): im=cv2.addWeighted(im,1,im,.35*(1-ts/.1),0)
    if S.get("frame")=="rec": im=(im*SCAN).astype(np.uint8)
    if S.get("frame")=="film": im=cv2.convertScaleAbs(im,alpha=1+.035*np.sin(i*1.9)*rng.random(),beta=0); g=rng.integers(0,26,(960,540),np.uint8); im=cv2.subtract(cv2.add(im,cv2.merge([cv2.resize(g,(W,H))]*3)),(13,13,13,0))
    if FRAME is not None: over(im,FRAME,0,0)
    if big is not None:
        u=min(1,(t-a)/.22); z=1+.35*(1-u)**2 if S["music"]=="tense" else .6+.4*(1-(1-u)**3)*(1+.12*np.sin(u*np.pi)); z=max(z,.05) if i>2 else 1
        q=big if abs(z-1)<.01 else cv2.resize(big,None,fx=z,fy=z,interpolation=cv2.INTER_AREA); over(im,q,(W-q.shape[1])//2,int(L.get("bigy",S["bigy"])-q.shape[0]/2),1 if i<3 else min(1,u*2))
    if ei in signs:
        q=signs[ei]; u=min(1,ts/.25); z=.7+.3*(1-(1-u)**3); p=q if u>=1 else cv2.resize(q,None,fx=z,fy=z,interpolation=cv2.INTER_AREA); over(im,p,(W-p.shape[1])//2,int(L.get("signy",520)-p.shape[0]/2),min(1,.3+u))
    for ca,cb,q in capL:
        if ca<=t<cb and not L.get("nocap"):
            u=min(1,(t-ca)/.13); z=.82+.18*(1-(1-u)**3); p=q if u>=1 else cv2.resize(q,None,fx=z,fy=z,interpolation=cv2.INTER_AREA); over(im,p,(W-p.shape[1])//2,int(L.get("capy",S["y"])-p.shape[0]/2),min(1,.35+u))
    if bot: over(im,labs[ei][0],(W-labs[ei][0].shape[1])//2,800); over(im,labs[ei][1],(W-labs[ei][1].shape[1])//2,1050)
    if tagp is not None: over(im,tagp,(W-tagp.shape[1])//2,L.get("tagy",1560))
    over(im,handle,(W-handle.shape[1])//2,1640 if S["music"]!="uplift" else 1640,.8)
    if S["music"]=="tense": g=rng.integers(0,14,(480,270),np.uint8); im=cv2.add(im,cv2.merge([cv2.resize(g,(W,H))]*3))
    if DUR-t<.35: im=(im*((DUR-t)/.35)).astype(np.uint8)
    enc.stdin.write(im.tobytes())
for q in act: act[q][1].p.kill(); act[q][1].bad>2 and print("WARNING clip too short",act[q][1].c["id"],act[q][1].bad)
enc.stdin.close(); assert enc.wait()==0; print("ok",OUT)
