# Finishing for the no-zone reel: OUT=<folder with frames/> python3 post.py check|render
import sys, subprocess, math, os, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
OUT=os.path.abspath(os.environ.get("OUT","work")); os.chdir(OUT)
W,H,FPS,N,DUR=1080,1920,24,336,14.0
CUTS=(0,2.6,4.8,10.0,11.8); ZT=(5.4,6.4,7.4,8.4)
Y=(255,206,0); R=(255,66,56); WH=(255,255,255)
def F(s,w="Black"): return ImageFont.truetype(f"/usr/share/fonts/opentype/inter/InterDisplay-{w}.otf",int(s))
def clamp(x,a=0,b=1): return max(a,min(b,x))
def sm(a,b,t): x=clamp((t-a)/(b-a)); return x*x*(3-2*x)
def lerp(a,b,x): return a+(b-a)*x
vy,vx=np.mgrid[0:H,0:W].astype(np.float32)
vig=(1-0.28*np.clip(((vx-W/2)/(W*0.75))**2+((vy-H/2)/(H*0.62))**2-0.25,0,1))[...,None]
def move(t):   # zoom punch + shake, shared by picture and labels
    amp=0
    for a,b,m in ((2.95,3.8,24),(1.1,1.35,6)): 
        if a<=t<b: amp=m*(1-(t-a)/(b-a))
    for z in ZT:
        if z<=t<z+0.2: amp=9*(1-(t-z)/0.2)
    z=1.0
    for c in CUTS:
        if c<=t<c+0.3 and c>0: z=1+0.12*(1-(t-c)/0.3)**2
    z=max(z,1+amp/300)
    return z,(1-z)*W/2+amp*math.sin(t*91),(1-z)*H/2+amp*math.cos(t*73)
def shot(t):
    f0=f"frames/{min(N-1,int(t*FPS+1e-6)):04d}.jpg"
    a=cv2.cvtColor(cv2.imread(f0),cv2.COLOR_BGR2RGB)
    if a.shape[1]!=W: a=cv2.resize(a,(W,H),interpolation=cv2.INTER_LANCZOS4)
    a=cv2.addWeighted(a,1.3,cv2.GaussianBlur(a,(0,0),1.4),-0.3,0)
    f=a.astype(np.float32); l=f.mean(2,keepdims=True)/255
    f+=(1-l)**2*np.array((-4,3,8),np.float32)+l**2*np.array((9,3,-8),np.float32)
    small=cv2.resize(np.clip(f-190,0,255),(W//4,H//4),interpolation=cv2.INTER_AREA)
    f=(f+0.5*cv2.resize(cv2.GaussianBlur(small,(0,0),4),(W,H)))*1.08*vig
    if t>=11.8: f*=0.66
    img=np.clip(f,0,255).astype(np.uint8); z,dx,dy=move(t)
    if z>1: img=cv2.warpAffine(img,np.float32([[z,0,dx],[0,z,dy]]),(W,H),borderMode=cv2.BORDER_REFLECT)
    return img
def project(P,t):   # ground point (x right, y forward) in the overhead shot; mirrors setcam in scene.py
    r=sm(0,1.0,t-4.8); p=np.array((1.85,lerp(-26,-21.5,r),lerp(30,45,r))); g=np.array((1.85,-9.6,0.))
    fw=g-p; fw/=np.linalg.norm(fw); rt=np.cross(fw,(0,0,1.)); rt/=np.linalg.norm(rt); up=np.cross(rt,fw)
    q=np.array((P[0],P[1],0.03))-p; d=q@fw; x=W/2+1700*(q@rt)/d; y=H/2+0.015*W-1700*(q@up)/d
    z,dx,dy=move(t); return x*z+dx,y*z+dy
def put(d,x,y,s,size,col=WH,w="Black",st=10): 
    f=F(size,w); assert f.getlength(s)<=1000,(s,f.getlength(s)); d.text((x,y),s,font=f,fill=col,anchor="mm",stroke_width=st,stroke_fill=(8,8,12))
def cap(d,y,lines,t0,t,size,cols):
    for i,s in enumerate(lines):
        a=t-t0-i*0.14
        if a>=0: put(d,540,y+i*size*1.12,s,min(size*(1+0.18*max(0,1-a/0.18)),size*990/F(size).getlength(s)),cols[i])
def frame(t):
    im=Image.fromarray(shot(t)); d=ImageDraw.Draw(im)
    if t<2.6: cap(d,390,["THE DRIVER","CAN'T SEE THIS CAR"],-1,t,96,[WH,R])
    elif t<4.8: cap(d,390,["…AND HE'S","MOVING OVER!"],2.65,t,116,[WH,R])
    elif t<10.0:
        cap(d,270,["4 BLIND SPOTS","AROUND EVERY TRUCK"],4.9,t,82,[Y,WH])
        for z0,P,s in zip(ZT,((0,3.4),(-3.45,-12.6),(0,-21.3),(6.6,-13.6)),("20 FT","1 LANE","30 FT","2 LANES")):
            a=t-z0-0.05
            if a>=0: x,y=project(P,t); put(d,x,y,s,52*(1+0.5*max(0,1-a/0.18)),WH,st=7)
        put(d,540,1600,"Source: FMCSA. Blind spots vary by truck.",32,WH,"Bold",5)
    elif t<11.8:
        cap(d,350,["CAN'T SEE THE DRIVER","IN HIS MIRROR?"],10.0,t,80,[WH,WH])
        cap(d,560,["HE CAN'T SEE YOU."],10.75,t,98,[Y])
    else:
        cap(d,560,["STAY OUT OF","THE NO-ZONE."],11.8,t,132,[WH,Y])
        cap(d,1270,["Send this to a","new driver"],12.4,t,62,[WH,WH])
        cap(d,1480,["@trucking_news_today"],12.8,t,58,[Y])
    if 2.6<=t<4.8: put(d,540,1600,"Animation",32,WH,"Bold",5)
    a=np.asarray(im)
    for c in CUTS[1:]:
        if c<=t<c+0.1: k=0.6*(1-(t-c)/0.1); a=cv2.addWeighted(a,1-k,np.full_like(a,255),k,0)
    return a
def sound(path):
    sr=48000; n=int(sr*DUR); x=np.zeros(n); rng=np.random.default_rng(4)
    tt=lambda l: np.arange(int(sr*l))/sr
    def add(t,s):
        i=max(0,int(t*sr)); s=s[:max(0,n-i)]; x[i:i+len(s)]+=s
    noise=lambda l,k: np.convolve(rng.standard_normal(int(sr*l)),np.ones(k)/k,"same")
    s=tt(DUR); x+=0.07*(np.sin(2*np.pi*46*s)+0.6*np.sin(2*np.pi*92*s)+0.3*np.sin(2*np.pi*138*s))*(1+0.4*np.sin(2*np.pi*10*s))
    k=tt(2.2); add(0,0.22*noise(2.2,9)*np.sin(np.pi*k/2.2)**2)                       # car rushing up
    b=60/124; t=0.0; i=0
    while t<DUR:
        k=tt(0.22); add(t,0.55*np.sin(2*np.pi*(47*k+55*(1-np.exp(-k*32))/32))*np.exp(-k*14))
        if i%2: k=tt(0.16); add(t,0.14*rng.standard_normal(len(k))*np.exp(-k*26))
        k=tt(0.05); add(t+b/2,0.06*np.diff(rng.standard_normal(len(k)+1))*np.exp(-k*80))
        k=tt(b*0.9); add(t,0.16*np.sin(2*np.pi*(55,55,65.4,49)[(i//4)%4]*k)*np.exp(-k*4)); t+=b; i+=1
    for j in range(40):                                                                 # turn signal clicks
        for ph in (0,0.55):
            c=(j+ph)/2.6
            if 1.1<c<4.8: k=tt(0.03); add(c,(0.2 if ph==0 else 0.13)*np.sin(2*np.pi*(1900 if ph==0 else 1400)*k)*np.exp(-k*160))
    for c in CUTS[1:]:
        w=noise(0.35,5); add(c-0.33,0.45*w*np.linspace(0,1,len(w))**3)
        k=tt(0.6); add(c,0.8*np.sin(2*np.pi*(40*k+40*(1-np.exp(-k*12))/12))*np.exp(-k*6))
    for f0 in (420,530):                                                                # car horn
        for a,l in ((2.75,0.22),(3.05,0.75)): k=tt(l); add(a,0.12*np.sign(np.sin(2*np.pi*f0*k))*np.minimum(1,k*60)*np.minimum(1,(l-k)*30))
    k=tt(1.0); ph=2*np.pi*np.cumsum(2000-500*k+40*np.sin(2*np.pi*31*k))/sr; add(2.95,(0.12*np.sin(ph)+0.1*noise(1.0,3))*np.minimum(1,k*30)*np.minimum(1,(1-k)*3))
    for i,c in enumerate(ZT):                                                           # each zone lands with a rising hit
        k=tt(0.45); f0=220*2**(i*3/12); add(c,(0.28*np.sin(2*np.pi*f0*k)+0.14*np.sin(4*np.pi*f0*k))*np.exp(-k*7)); add(c,0.7*np.sin(2*np.pi*50*k)*np.exp(-k*11))
    x=np.tanh(x*1.1); x*=np.minimum(1,(DUR-np.arange(n)/sr)/0.4); x=x/np.abs(x).max()*0.8
    w=wave.open(path,"wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x*32767).astype(np.int16).tobytes()); w.close()
if sys.argv[1]=="check":
    ts=[float(v) for v in os.environ.get("T","0,1.9,3.4,9.2,11.3,13.4").split(",")]
    sheet=Image.new("RGB",(1620,1920))
    for k,t in enumerate(ts[:6]): sheet.paste(Image.fromarray(frame(t)).resize((540,960)),((k%3)*540,(k//3)*960))
    sheet.save("check.jpg",quality=88)
else:
    sound("sound.wav")
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1920","-r","24","-i","-","-i","sound.wav","-af","loudnorm=I=-14:TP=-1.5",
      "-c:v","libx264","-preset","veryfast","-crf","17","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-ar","48000","-movflags","+faststart","-shortest","tmp.mp4"],stdin=subprocess.PIPE)
    for i in range(N): p.stdin.write(frame(i/FPS).tobytes())
    p.stdin.close(); assert p.wait()==0; os.rename("tmp.mp4","truck_no_zone.mp4")
