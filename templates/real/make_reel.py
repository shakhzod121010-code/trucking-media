# Real-footage reel: python3 make_reel.py spec.json clips_dir voice_dir out.mp4
# spec: {"voice","speed","source_note",[line,...]}; line: {"say","gap","clips":[[id,start,cx0,cx1,zoom0,zoom1,speed,weight],...],"note"?}
# *word* in "say" is shown in yellow. shown|spoken_words reads a figure aloud differently (e.g. $4.79|four_seventy-nine; the form {four seventy-nine|$4.79} also works). cx = horizontal centre of the 9:16 crop, 0..1.
import sys, json, subprocess, os, math, re
import numpy as np, cv2, soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from kokoro_onnx import Kokoro
spec=json.load(open(sys.argv[1])); CL,VD,OUT=sys.argv[2:5]
W,H,FPS,SR=1080,1920,30,48000
font=lambda s,w="Bold": ImageFont.truetype(f"/usr/share/fonts/opentype/inter/InterDisplay-{w}.otf",s)
# ---------- voice, one take per sentence so captions stay in step
k=Kokoro(f"{VD}/kokoro-v1.0.onnx",f"{VD}/voices-v1.0.bin")
T=spec.get("lead",0.25); voice=[]; caps=[]; scenes=[]
def trim(a):
    i=np.where(np.abs(a)>0.012)[0]; return a[max(0,i[0]-600):i[-1]+1800]
for L in spec["lines"]:
    t0=T if scenes else 0
    for sent in re.split(r"(?<=[.!?])\s+",re.sub(r"\{([^|}]+)\|([^}]+)\}",lambda m:m[2].replace(" ","~")+"|"+m[1].replace(" ","_"),L["say"])):
        sent=sent.strip()
        if not re.search("[A-Za-z0-9]",sent): continue
        toks=sent.split(); spoken=" ".join(w.split("|")[-1].replace("_"," ") for w in toks).replace("*","")
        a,sr=k.create(spoken,voice=spec["voice"],speed=L.get("speed",spec.get("speed",1.0)),lang="en-us")
        a=trim(a); n=int(len(a)*SR/sr); a=np.interp(np.linspace(0,len(a)-1,n),np.arange(len(a)),a); voice.append((T,a))
        words=[w.split("|")[0].replace("~","\u00a0")+(w[-1] if "|" in w and w[-1] in ",.!?;" else "") for w in toks]; cost=[len(t.split("|")[-1].strip("*.,!?"))+2+(4 if t[-1] in ",;" else 0) for t in toks]; tot=sum(cost); u=T; ch=[]; cs=T
        for i,w in enumerate(words):
            ch.append(w); u+=cost[i]/tot*n/SR
            if len(" ".join(ch).replace("*",""))>=15 or len(ch)==4 or w[-1] in ",.!?" or i==len(words)-1:
                caps.append([cs,u,ch]); ch=[]; cs=u
        T+=n/SR+L.get("sgap",0.18)
    T+=L.get("gap",0.25); scenes.append([t0,T,L])
DUR=T+spec.get("tail",1.4); scenes[-1][1]=DUR
for a,b in zip(caps,caps[1:]):
    if b[0]-a[1]<0.35: a[1]=b[0]
    else: a[1]+=0.25
caps[-1][1]=min(DUR,caps[-1][1]+0.6)
shots=[]
for a,b,L in scenes:
    ws=[c[7] for c in L["clips"]]; t=a
    for c in L["clips"]: d=(b-a)*c[7]/sum(ws); shots.append([t,t+d,c,L.get("note")]); t+=d
# ---------- sound
n=int(DUR*SR); vo=np.zeros(n)
for t,a in voice: i=int(t*SR); a=a[:n-i]; vo[i:i+len(a)]+=a
rng=np.random.default_rng(7); mu=np.zeros(n+SR*4)
def note(t,f,v,l=3.2):
    x=np.arange(int(l*SR))/SR; s=sum(g*np.sin(2*np.pi*f*h*(1+0.0004*h*h)*x)*np.exp(-x*(0.9+0.55*h)) for h,g in ((1,1),(2,.42),(3,.18),(4,.09),(5,.04)))
    s*=np.minimum(1,x*180)*np.minimum(1,(l-x)*6); i=int(t*SR); s=s[:max(0,len(mu)-i)]; mu[i:i+len(s)]+=v*s
hz=lambda m: 440*2**((m-69)/12)
chords=[(48,[60,64,67,72]),(47,[59,62,67,71]),(45,[57,60,64,69]),(41,[57,60,65,69])]; bar=60/72*4; t=0; b=0
while t<DUR:
    r,c=chords[b%4]; note(t,hz(r),0.5,4.5); note(t,hz(r-12),0.35,4.5)
    for j,p in enumerate((0,1,2,3,2,1,2,1)): note(t+j*bar/8,hz(c[p]),0.17+0.05*(j==0)+0.02*rng.random())
    if b>=2: x=np.arange(int(bar*SR))/SR; i=int(t*SR); s=sum(np.sin(2*np.pi*hz(q)*x*(1+d)) for q in c[:3] for d in (-.0015,.0015))*np.sin(np.pi*x/bar); s=s[:len(mu)-i]; mu[i:i+len(s)]+=0.022*s
    t+=bar; b+=1
ir=rng.standard_normal(int(2.2*SR))*np.exp(-np.arange(int(2.2*SR))/SR*3.2); L_=1<<int(np.ceil(np.log2(len(mu)+len(ir))))
wet=np.fft.irfft(np.fft.rfft(mu,L_)*np.fft.rfft(ir,L_),L_)[:len(mu)]; mu=mu/np.abs(mu).max()+0.5*wet/np.abs(wet).max(); mu=mu[:n]; mu/=np.abs(mu).max()
env=np.convolve(np.abs(vo),np.ones(SR//5)/(SR//5),"same"); env=np.clip(env/ (env.max()*0.25),0,1); env=np.convolve(env,np.ones(SR//4)/(SR//4),"same")
fx=np.zeros(n)
def passby(t,l,v):
    x=np.linspace(-1,1,int(l*SR)); s=rng.standard_normal(len(x)); s=np.convolve(s,np.ones(28)/28,"same"); s=s/s.std()*np.exp(-(x*2.6)**2); i=int(t*SR); s=s[:n-i]; fx[i:i+len(s)]+=v*s
for a,b_,c,_ in shots:
    if len(c)>8: passby(max(0,a),min(b_-a+0.5,3.0),c[8])
vo=vo/np.abs(vo).max(); fade=np.minimum(1,(DUR-np.arange(n)/SR)/1.6)
sf.write("/tmp/vo.wav",vo,SR); sf.write("/tmp/bg.wav",(0.34*mu*(1-0.55*env)+fx)*fade,SR)
# ---------- picture
def reader(c,dur):
    id_,st,_,_,_,_,sp=c[:7]; w,h=map(int,subprocess.check_output(["ffprobe","-v","error","-select_streams","v","-show_entries","stream=width,height","-of","csv=p=0",f"{CL}/{id_}.mp4"]).decode().strip().split(","))
    ow=int(round(w*2112/h/2)*2) if w>h else 1188; oh=2112
    p=subprocess.Popen(["ffmpeg","-loglevel","error","-ss",str(st),"-t",str(dur*sp+0.4),"-i",f"{CL}/{id_}.mp4","-vf",f"setpts=PTS/{sp},fps={FPS},scale={ow}:{oh}:flags=lanczos","-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
    return p,ow,oh
vy,vx=np.mgrid[0:H,0:W].astype(np.float32); vig=(1-0.30*np.clip(((vx-W/2)/(W*.8))**2+((vy-H/2)/(H*.65))**2-0.2,0,1))[...,None]
low=(1-0.38*np.exp(-((vy-1290)/210)**2))[...,None]
grain=[cv2.resize(rng.normal(0,1,(960,540)).astype(np.float32),(W,H))[...,None]*1.8 for _ in range(6)]
x=np.linspace(0,1,256); cur=(255*(x+0.10*np.sin(2*np.pi*(x-0.5))/1.6*1.2)).clip(0,255)
lut=np.stack((cur*1.02+3*x,cur,cur*0.97+7*(1-x)),1).clip(0,255).astype(np.uint8)[None]
def caption(im,t):
    for a,b,ws in caps:
        if a<=t<b:
            f=font(84,"ExtraBold"); sp=22; seg=[(w.replace("*",""),"*" in w) for w in ws]; lines=[[]]; 
            for s in seg:
                if lines[-1] and sum(f.getlength(q[0])+sp for q in lines[-1])+f.getlength(s[0])>900: lines.append([])
                lines[-1].append(s)
            z=1-0.06*max(0,1-(t-a)/0.12); al=int(255*min(1,(t-a)/0.08+0.25)); lay=Image.new("RGBA",(W,300),(0,0,0,0)); sh=Image.new("L",(W,300),0); d=ImageDraw.Draw(lay); ds=ImageDraw.Draw(sh)
            for j,l in enumerate(lines):
                tw=sum(f.getlength(q[0]) for q in l)+sp*(len(l)-1); X=(W-tw)/2; Yy=150+(j-(len(lines)-1)/2)*100
                for s,y in l: ds.text((X,Yy+4),s,font=f,fill=235,anchor="lm",stroke_width=4); d.text((X,Yy),s,font=f,fill=((255,206,64) if y else (255,255,255))+(al,),anchor="lm"); X+=f.getlength(s)+sp
            im.paste((0,0,0),(0,1140),sh.filter(ImageFilter.GaussianBlur(9)).point(lambda v:int(v*0.85))); 
            if z<1: q=lay.resize((int(W*z),int(300*z)),Image.LANCZOS); lay=Image.new("RGBA",(W,300),(0,0,0,0)); lay.paste(q,((W-q.width)//2,(300-q.height)//2))
            im.paste(lay,(0,1140),lay)
    return im
# "big": [[text,size,"w"|"y"],...] = large figure card above the picture for the whole line
def card(im,rows):
    hs=[int(sz*1.25) for _,sz,_ in rows]; top=520; box=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(box)
    wd=max(font(sz,"ExtraBold").getlength(tx) for tx,sz,_ in rows)+100
    d.rounded_rectangle(((W-wd)/2,top-30,(W+wd)/2,top+sum(hs)+30),36,fill=(10,12,16,175)); y=top
    for (tx,sz,c),h in zip(rows,hs): d.text((540,y+h/2),tx,font=font(sz,"ExtraBold"),fill=(255,206,64) if c=="y" else (255,255,255),anchor="mm"); y+=h
    im.paste(box,(0,0),box)
def strip(im,y,s,size):
    f=font(size,"SemiBold"); w=f.getlength(s)/2+24; h=size*0.85; box=tuple(int(v) for v in (540-w,y-h,540+w,y+h)); q=im.crop(box); m=Image.new("L",q.size,0)
    ImageDraw.Draw(m).rounded_rectangle((0,0,q.width-1,q.height-1),radius=int(h*.45),fill=140); q.paste((0,0,0),(0,0),m); im.paste(q,box[:2]); ImageDraw.Draw(im).text((540,y),s,font=f,fill=(255,255,255),anchor="mm")
enc=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i","/tmp/vo.wav","-i","/tmp/bg.wav","-filter_complex",
 "[1:a]highpass=f=80,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1:g=2,acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=1.6[v];[2:a]volume=0.8[b];[v][b]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5[a]",
 "-map","0:v","-map","[a]","-c:v","libx264","-preset","veryfast","-crf","23","-maxrate","7M","-bufsize","14M","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-ar","48000","-movflags","+faststart","-t",f"{DUR:.3f}",OUT],stdin=subprocess.PIPE)
N=int(DUR*FPS); f_=0
for s,(a,b,c,noteT) in enumerate(shots):
    end=N if s==len(shots)-1 else int(round(b*FPS)); p,ow,oh=reader(c,(end-f_)/FPS); last=None; m=end-f_
    for i in range(m):
        raw=p.stdout.read(ow*oh*3)
        if len(raw)==ow*oh*3: last=np.frombuffer(raw,np.uint8).reshape(oh,ow,3)
        elif i<m-3: print("WARNING clip too short",c[0],i,m)
        u=i/max(1,m-1); z=c[4]+(c[5]-c[4])*u; cw,chh=W*1.1/z,H*1.1/z; cx=np.clip((c[2]+(c[3]-c[2])*u)*ow,cw/2,ow-cw/2); cy=np.clip((c[10] if len(c)>10 else 0.5)*oh,chh/2,oh-chh/2)
        M=np.float32([[W/cw,0,-(cx-cw/2)*W/cw],[0,H/chh,-(cy-chh/2)*H/chh]]); fr=cv2.warpAffine(last,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        fr=cv2.LUT(fr,lut) if False else np.stack([lut[0,:,q][fr[...,q]] for q in range(3)],-1)
        t=f_/FPS; g=fr.astype(np.float32); G=c[9] if len(c)>9 else 1; g=(255*(g/255)**(1/G) if G!=1 else g)*vig*low+grain[f_%6]; g*=min(1,(DUR-t)/0.7)
        im=Image.fromarray(g.clip(0,255).astype(np.uint8)); to=(f_+0.5)/FPS  # overlays switch on the same frame as the (rounded) cut
        im=caption(im,to); d=ImageDraw.Draw(im)
        big=next((L.get("big") for x0,x1,L in scenes if x0<=to<x1),None)
        if big: card(im,big)
        if noteT: strip(im,1470,noteT,34 if len(noteT)<48 else 32)
        strip(im,300,"@trucking_news_today",36)
        enc.stdin.write(im.tobytes()); f_+=1
    p.kill()
enc.stdin.close(); assert enc.wait()==0
print("duration",round(DUR,2),"shots",len(shots)); [print(f"{a:5.2f}-{b:5.2f} {c[0]}") for a,b,c,_ in shots]
