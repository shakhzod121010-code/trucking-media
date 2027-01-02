# Teaching Reel: python3 build.py spec.json CLIPS_DIR VOICE_DIR out.mp4
# Footage on top, spoken words in the band, and a panel that teaches (steps, numbers, tables, diagrams) below.
# spec: {"tag","accent":[r,g,b],"key":0,"lines":[{"say","gap","clips":[{"id","t","cx":[a,b],"cy","z":[a,b],"w","g"}],"src","panel":{"type":...}}]}
# *word* = accent colour, {spoken|shown} = read one way, shown another. Panel types: see P_* functions.
import sys, json, subprocess, re, os
import numpy as np, cv2, soundfile as sf
from scipy.signal import butter, sosfilt
from PIL import Image, ImageDraw, ImageFont
from kokoro_onnx import Kokoro
spec=json.load(open(sys.argv[1])); CL,VD,OUT=sys.argv[2:5]; W,H,FPS,SR=1080,1920,30,48000; HERE=os.path.dirname(os.path.abspath(__file__))
FT,BAND,PY,PH=800,120,930,600          # footage height, caption band, panel top, panel height
AC=tuple(spec.get("accent",[255,190,40])); BG=(14,18,26); CARD=(27,33,46); TX=(245,247,250); MU=(165,175,192); RED=(255,86,72); GR=(70,205,125)
_f={}
def F(w,s): return _f.setdefault((w,s),ImageFont.truetype(f"{HERE}/fonts/InterDisplay-{w}.otf",s))
def fit(s,w,size,maxw):
    while F(w,size).getlength(s)>maxw: size-=2
    return F(w,size)
# ---- voice
k=Kokoro(f"{VD}/kokoro-v1.0.onnx",f"{VD}/voices-v1.0.bin"); T=.15; voice=[]; caps=[]; sc=[]
def trim(a): i=np.where(np.abs(a)>.012)[0]; return a[max(0,i[0]-600):i[-1]+1800]
for L in spec["lines"]:
    t0=T if sc else 0; L["_s"]=[]
    for sent in re.split(r"(?<=[.!?])\s+",re.sub(r"\{([^|}]+)\|([^}]+)\}",lambda m:m[2].replace(" ","~")+"|"+m[1].replace(" ","_"),L["say"])):
        if not re.search("[A-Za-z0-9]",sent): continue
        L["_s"].append(T-t0); toks=sent.split(); a,sr=k.create(" ".join(w.split("|")[-1].replace("_"," ") for w in toks).replace("*",""),voice=spec.get("voice","af_bella"),speed=L.get("speed",spec.get("speed",1.0)),lang="en-us")
        a=trim(a); n=int(len(a)*SR/sr); a=np.interp(np.linspace(0,len(a)-1,n),np.arange(len(a)),a); voice.append((T,a)); u=cs=T; ch=[]
        words=[w.split("|")[0].replace("~","\u00a0")+(w[-1] if "|" in w and w[-1] in ",.!?:" and w.split("|")[0][-1]!=w[-1] else "") for w in toks]; cost=[len(t.split("|")[-1].strip("*.,!?"))+2+(4 if t[-1] in ",;:" else 0) for t in toks]
        for i,w in enumerate(words):
            ch.append(w); u+=cost[i]/sum(cost)*n/SR
            if (len(" ".join(ch).replace("*",""))>=20 and not (i+1<len(words) and words[i+1][-1] in ",.!?:")) or w[-1] in ",.!?:" or i==len(words)-1: caps.append([cs,u,ch]); ch=[]; cs=u
        T+=n/SR+.14
    T+=L.get("gap",.18); sc.append([t0,T,L])
DUR=T+spec.get("tail",1.1); sc[-1][1]=DUR
for a,b in zip(caps,caps[1:]): a[1]=b[0] if b[0]-a[1]<.45 else a[1]+.3
caps[0][0]=0; caps[-1][1]=min(DUR,caps[-1][1]+.7); print("duration",round(DUR,2)); [print(f"{a:5.2f}-{b:5.2f} {L['say'][:70]}") for a,b,L in sc]
# ---- sound: quiet steady bed, a tick when a step appears
n=int(DUR*SR); vo=np.zeros(n); rng=np.random.default_rng(3); ky=spec.get("key",0); hz=lambda m:440*2**((m+ky-69)/12); ar=lambda l:np.arange(int(l*SR))/SR
for t,a in voice: i=int(t*SR); a=a[:n-i]; vo[i:i+len(a)]+=a
mu=np.zeros(n+4*SR); fx=np.zeros(n+2*SR)
def put(b,t,s,v): i=int(t*SR); s=s[:max(0,len(b)-i)]; b[i:i+len(s)]+=v*s
lp=lambda x,f: sosfilt(butter(2,f,"low",fs=SR,output="sos"),x)
def mal(m,l=.7): x=ar(l); return (np.sin(2*np.pi*hz(m)*x)+.35*np.sin(2*np.pi*hz(m)*4*x)*np.exp(-x*18))*np.exp(-x*6)*np.minimum(1,x*400)
def pad(ms,l): x=ar(l); return lp(sum(np.sin(2*np.pi*hz(m)*(1+d)*x)+.25*np.sin(4*np.pi*hz(m)*x) for m in ms for d in(-.002,.002)),1500)*np.minimum(1,np.minimum(x/.6,(l-x)/.6))/len(ms)
kick=lambda:(lambda x:np.sin(2*np.pi*(46*x+8*(1-np.exp(-x*28))))*np.exp(-x*11))(ar(.35))
q=60/spec.get("bpm",104); t=0; b=0; C=[(45,[57,60,64]),(41,[57,60,65]),(48,[55,60,64]),(43,[55,59,62])]
while t<DUR:
    r,c=C[b%4]; put(mu,t,pad([r]+c,4*q+.6),.32); [put(mu,t+z*q/2,mal([c[0],c[2],c[1],c[2]][z%4]+12),.17 if z%2 else .24) for z in range(8)]; [put(mu,t+z*q,kick(),.5) for z in (0,2)]; t+=4*q; b+=1
mu=mu[:n]/np.abs(mu[:n]).max(); tick=(lambda x:np.sin(2*np.pi*1500*x)*np.exp(-x*70)+.5*np.sin(2*np.pi*2250*x)*np.exp(-x*90))(ar(.12)); hit=(lambda x:np.sin(2*np.pi*(40*x+10*(1-np.exp(-x*16))))*np.exp(-x*4))(ar(.9))
# ---- panels: each returns an RGB image for time u (seconds since the line started) and s = start of each sentence
def base(): im=Image.new("RGB",(W,PH),BG); return im,ImageDraw.Draw(im)
def ease(u,t,d=.22): x=min(1,max(0,(u-t)/d)); return 1-(1-x)**3
def mix(a,b,x): return tuple(int(p+(q-p)*x) for p,q in zip(a,b))
def title(d,s,y=44): d.text((60,y),s,font=fit(s,"Bold",44,960),fill=MU,anchor="lm")
def P_steps(p,u,s):        # items [[number,text],...], on = index lit now, done = how many earlier ones ticked; at = appear times
    im,d=base(); title(d,p["title"]); n_=len(p["items"]); h=p.get("h",min(150,(PH-90)//n_)); at=p.get("at",[0]*n_); on=p.get("on",-1)
    for i,(num,tx) in enumerate(p["items"]):
        a=ease(u,at[i]); 
        if a<=0: continue
        lit=(i==on) or on==-1; y=84+i*h; x=int(40*(1-a)); bg=mix(BG,(44,53,74) if i==on else CARD,a); d.rounded_rectangle((44+x,y,1036+x,y+h-14),22,fill=bg)
        if i==on: d.rounded_rectangle((44+x,y,56+x,y+h-14),6,fill=AC)
        cy=y+(h-14)/2; col=mix(bg,AC if lit else MU,a); d.ellipse((82+x,cy-32,146+x,cy+32),fill=col); d.text((114+x,cy),str(num),font=F("Black",40),fill=BG,anchor="mm")
        ls=tx.split("|"); f=min((fit(l,"SemiBold",44,840) for l in ls),key=lambda q:q.size); f=F("SemiBold",min(f.size,int((h-24)/(len(ls)*1.18)))); [d.text((176+x,cy+(j-(len(ls)-1)/2)*f.size*1.18),l,font=f,fill=mix(bg,TX if lit else MU,a),anchor="lm") for j,l in enumerate(ls)]
    return im
def P_big(p,u,s):          # one number with a label; bar = share 0-1
    im,d=base(); title(d,p.get("title","")); a=ease(u,p.get("t",0),.3); f=fit(p["num"],"Black",230,940); d.text((60,230),p["num"],font=f,fill=mix(BG,tuple(p.get("col",AC)),a),anchor="lm")
    if "bar" in p: d.rounded_rectangle((60,362,1020,398),18,fill=CARD); d.rounded_rectangle((60,362,60+max(36,960*p["bar"]*ease(u,.2,.9)),398),18,fill=tuple(p.get("col",AC)))
    [d.text((60,452+j*58),l,font=fit(l,"SemiBold",48,960),fill=TX,anchor="lm") for j,l in enumerate(p["label"].split("|"))]; return im
def P_table(p,u,s):        # head [..], rows [[..]], on = lit row(s) with times
    im,d=base(); title(d,p["title"]); xs=p.get("xs",[60,470,770]); [d.text((x,106),h_,font=F("Bold",36),fill=AC,anchor="lm") for x,h_ in zip(xs,p["head"])]; h=min(130,(PH-150)//len(p["rows"]))
    for i,r in enumerate(p["rows"]):
        a=ease(u,p.get("at",[0]*9)[i]); y=140+i*h; d.rounded_rectangle((40,y,1040,y+h-12),18,fill=mix(CARD,(52,62,86),a)); [d.text((x,y+(h-12)/2),c,font=fit(c,"Black" if j else "SemiBold",62 if j else 46,p.get("w0",390) if j==0 else 280),fill=mix(MU,TX if j==0 else RED if c.startswith(('Lose','OUT')) else AC,a),anchor="lm") for j,(x,c) in enumerate(zip(xs,r))]
    if p.get("foot"): d.text((60,140+len(p["rows"])*h+44),p["foot"],font=fit(p["foot"],"Bold",44,960),fill=TX,anchor="lm")
    return im
def P_calc(p,u,s):         # rows [[label,value,time]], total [label,value,time]
    im,d=base(); title(d,p["title"]); n_=len(p["rows"]); h=min(100,(PH-230)//n_)
    for i,(l,v,t_) in enumerate(p["rows"]):
        a=ease(u,t_); 
        if a>0: y=84+i*h; d.text((60,y+h/2),l,font=fit(l,"SemiBold",44,650),fill=mix(BG,TX,a),anchor="lm"); d.text((1020,y+h/2),v,font=F("Black",52),fill=mix(BG,TX,a),anchor="rm"); d.line((60,y+h-1,1020,y+h-1),fill=mix(BG,(52,60,78),a),width=2)
    l,v,t_=p["total"]; a=ease(u,t_)
    if a>0: d.rounded_rectangle((40,PH-128,1040,PH-8),24,fill=mix(BG,AC,a)); d.text((74,PH-68),l,font=fit(l,"Bold",46,600),fill=BG,anchor="lm"); d.text((1006,PH-68),v,font=F("Black",84),fill=BG,anchor="rm")
    return im
def P_flow(p,u,s):         # nodes [text], broken = index of the broken link (None = all fine)
    im,d=base(); title(d,p["title"]); n_=len(p["nodes"]); h=(PH-90)//n_; br=p.get("broken"); tb=p.get("tb",0)
    for i,tx in enumerate(p["nodes"]):
        a=ease(u,p.get("at",[.12*j for j in range(n_)])[i]); y=84+i*h; bad=br is not None and i>br and u>=tb; col=RED if bad else GR
        if i and a>0: 
            c=RED if (br==i-1 and u>=tb) else (70,80,100); d.line((112,y-26,112,y+6),fill=c,width=8)
        if a<=0: continue
        d.rounded_rectangle((44,y,1036,y+h-30),22,fill=mix(BG,CARD,a)); cy=y+(h-30)/2; d.ellipse((84,cy-28,140,cy+28),fill=mix(BG,col,a))
        if bad: d.line((100,cy-12,124,cy+12),fill=BG,width=8); d.line((100,cy+12,124,cy-12),fill=BG,width=8)
        else: d.line([(98,cy+1),(108,cy+12),(127,cy-11)],fill=BG,width=8,joint="curve")
        t_=tx[1] if isinstance(tx,list) and bad else (tx[0] if isinstance(tx,list) else tx); d.text((176,cy),t_,font=fit(t_,"SemiBold",46,830),fill=mix(BG,RED if bad else TX,a),anchor="lm")
    return im
def P_card(p,u,s):         # mock paper document with a stamp
    im,d=base(); d.rounded_rectangle((90,30,990,PH-30),18,fill=(240,238,228)); d.text((540,82),p["title"],font=fit(p["title"],"Black",42,840),fill=(40,44,56),anchor="mm"); d.line((130,116,950,116),fill=(150,150,145),width=3)
    for i,(l,v,*t_) in enumerate(p["rows"]):
        if t_ and u<t_[0]: continue
        y=166+i*p.get("rh",76); d.text((130,y),l,font=F("Medium",32),fill=(74,78,88),anchor="lm"); d.text((470,y),v,font=fit(v,"SemiBold",36,500),fill=(40,44,56),anchor="lm")
        if p.get("ring")==i and u>=p.get("t",1): w_=fit(v,"SemiBold",36,500).getlength(v); d.ellipse((440,y-36,500+w_,y+36),outline=(214,40,32),width=7)
    d.text((130,PH-62),p.get("note","EXAMPLE"),font=F("Bold",p.get("nf",28)),fill=(30,34,46) if p.get("nf") else (112,110,102),anchor="lm"); a=ease(u,p.get("t",1),.18) if p.get("stamp") else 0
    if a>0:
        f=fit(p["stamp"],"Black",84,760); w=int(f.getlength(p["stamp"]))+80; st=Image.new("RGBA",(w,150),(0,0,0,0)); q=ImageDraw.Draw(st); q.rounded_rectangle((5,5,w-6,144),18,fill=(240,238,228,215),outline=(214,40,32,255),width=10); q.text((w/2,75),p["stamp"],font=f,fill=(214,40,32,255),anchor="mm"); z=1+.5*(1-a); st=st.resize((int(w*z),int(150*z))).rotate(9,expand=True,resample=Image.BICUBIC); im.paste(st,(540-st.width//2,p.get("sy",330)-st.height//2),st)
    return im
def P_msg(p,u,s):          # text message to the broker
    im,d=base(); title(d,p["title"]); f=F("SemiBold",45); ls=p["text"].split("|"); h=len(ls)*62+60; d.rounded_rectangle((90,100,1036,100+h),40,fill=(38,110,235)); d.polygon([(1000,100+h-50),(1060,100+h),(960,100+h-8)],fill=(38,110,235)); m=int(max(0,(u-.2))*42)
    for j,l in enumerate(ls): d.text((130,130+31+j*62),l[:max(0,m)],font=fit(l,"SemiBold",45,860),fill="white",anchor="lm"); m-=len(l)
    if p.get("foot"): d.text((1030,100+h+44),p["foot"],font=F("Medium",36),fill=MU,anchor="rm")
    return im
def P_time(p,u,s):         # detention timeline: marks [[label,time text,pos 0-1,col]], bars [[a,b,label,col,t]]
    im,d=base(); title(d,p["title"]); x=lambda v:90+900*v; y=250
    d.rounded_rectangle((x(0),y-16,x(1),y+16),16,fill=CARD)
    for a_,b_,l,c,t_ in p["bars"]:
        e=ease(u,t_,.6); c=tuple(c); xe=x(a_+(b_-a_)*e)
        if e>0: d.rounded_rectangle((x(a_),y-34,max(x(a_)+4,xe),y+34),10,fill=c); d.text(((x(a_)+x(b_))/2,y),l,font=fit(l,"Black",38,900*(b_-a_)-16),fill=BG,anchor="mm") if e>.9 else None
    for l,tm,v,up in p["marks"]: yy=y-(92 if up else -92); d.line((x(v),y-(56 if up else -36),x(v),y-(36 if up else -56)),fill=MU,width=4); an="lm" if v<.05 else "rm" if v>.95 else "mm"; xx=x(v)-(20 if v<.05 else -20 if v>.95 else 0); d.text((xx,yy-(18 if up else -18)-10),tm,font=F("Bold",40),fill=TX,anchor=an); d.text((xx,yy+(18 if up else 54)-(6 if up else 0)),l,font=F("Medium",32),fill=MU,anchor=an)
    if p.get("total"):
        l,v,t_=p["total"]; a=ease(u,t_)
        if a>0: d.rounded_rectangle((40,PH-150,1040,PH-20),24,fill=mix(BG,AC,a)); d.text((74,PH-85),l,font=fit(l,"Bold",44,620),fill=BG,anchor="lm"); d.text((1006,PH-85),v,font=F("Black",88),fill=BG,anchor="rm")
    return im
def P_axles(p,u,s):        # top view of a 5-axle combination, 10 brakes, bad = list of [index,time]
    im=Image.new("RGB",(W*2,PH*2),BG); d=ImageDraw.Draw(im); S=2; r=lambda b,c,q=10: d.rounded_rectangle([v*S for v in b],q*S,fill=c)
    r((70,215,330,385),(66,78,104),24); r((90,235,150,365),(120,140,175),10); r((345,205,1010,395),(46,55,74),14); r((330,285,400,315),(66,78,104),4)
    axl=[125,345,425,860,940]; bad={i:t_ for i,t_ in p["bad"]}
    for j,ax in enumerate(axl):
        r((ax-5,170,ax+5,430),(90,100,120),2)
        for sd in (0,1):
            i=j*2+sd; b=i in bad and u>=bad[i]; c=RED if b else GR; yy=(150,408)[sd]; g=6 if b and int(u*5)%2 else 0; r((ax-32-g,yy-g,ax+32+g,yy+44+g),c,10)
    im=im.resize((W,PH),Image.LANCZOS); d=ImageDraw.Draw(im); title(d,p["title"]); m=sum(u>=t_ for _,t_ in p["bad"]); a=ease(u,p.get("t",1.5)); d.text((60,540),p["foot"],font=fit(p["foot"],"Black",60,960),fill=mix(BG,RED,a),anchor="lm"); return im
def P_push(p,u,s):         # brake chamber: pushrod moves out, a ruler shows the travel
    im=Image.new("RGB",(W*2,PH*2),BG); d=ImageDraw.Draw(im); R=lambda b,c,q=8: d.rounded_rectangle([v*2 for v in b],q*2,fill=c); st=p.get("stage",0); mv=0
    if st>=1: x_=max(0,u-p.get("t",.6)); mv=150*min(1,x_/.7) 
    R((90,150,330,450),(96,108,132),60); R((318,130,352,470),(130,144,172),10); R((352,280,372,320),(70,80,100),4)
    R((352,286,760+mv,314),(205,212,224),6); R((740+mv,262,800+mv,338),(150,160,180),12); R((765+mv,250,800+mv,520),(120,132,158),14); d.ellipse([v*2 for v in (742+mv,480,822+mv,560)],fill=(150,160,180))
    d.rectangle([v*2 for v in (362+mv,268,372+mv,332)],fill=AC)
    if st>=1 and mv>4: d.line([v*2 for v in (367,370,367,424)],fill=TX,width=6); d.line([v*2 for v in (367+mv,340,367+mv,424)],fill=AC,width=6); d.line([v*2 for v in (367,404,367+mv,404)],fill=TX,width=8)
    im=im.resize((W,PH),Image.LANCZOS); d=ImageDraw.Draw(im); title(d,p["title"])
    d.text((210,300),"BRAKE|CHAMBER".replace("|","\n"),font=F("Bold",34),fill=BG,anchor="mm",align="center"); 
    if st==0: d.text((400,220),"Mark the pushrod here",font=F("Bold",42),fill=AC,anchor="lm"); d.line((420,244,374,272),fill=AC,width=5)
    elif mv>=149: d.text((400,220),"Measure this distance",font=F("Bold",42),fill=TX,anchor="lm"); d.text((540,404),"STROKE",font=F("Black",44),fill=AC,anchor="lm")
    return im
def P_domain(p,u,s):       # real vs look-alike email domain; a, b = [before, differing part, after]; t = when the fake appears
    im,d=base(); title(d,p["title"]); f=F("Bold",52)
    for k_,(lab,key,col,t_,y) in enumerate([("REAL","a",GR,0,90),("FAKE","b",RED,p.get("t",1),310)]):
        al=ease(u,t_)
        if al<=0: continue
        d.rounded_rectangle((44,y,1036,y+190),22,fill=mix(BG,CARD,al)); d.text((80,y+44),lab,font=F("Black",40),fill=mix(BG,col,al),anchor="lm"); x=80
        for j,q in enumerate(p[key]):
            w=f.getlength(q)
            if j==1: d.rounded_rectangle((x-2,y+92,x+w+2,y+164),10,fill=mix(BG,col,al))
            d.text((x,y+128),q,font=f,fill=mix(BG,BG if j==1 else TX,al),anchor="lm"); x+=w
    a=ease(u,p.get("t",1)+.5); d.text((60,548),p["foot"],font=fit(p["foot"],"Black",48,960),fill=mix(BG,AC,a),anchor="lm"); return im
def P_tires(p,u,s):        # top view of a tandem tractor, the four chained drive tires light up at time t
    im=Image.new("RGB",(W*2,PH*2),BG); d=ImageDraw.Draw(im); r=lambda b,c,q=10: d.rounded_rectangle([v*2 for v in b],q*2,fill=c)
    r((160,215,400,375),(120,140,175),30); r((390,255,930,335),(66,78,104),8)
    for ax in (235,):
        r((ax-6,180,ax+6,410),(90,100,120),2); r((ax-42,150,ax+42,196),(90,100,120)); r((ax-42,394,ax+42,440),(90,100,120))
    on=u>=p.get("t",.6)
    for ax in (700,850):
        r((ax-7,150,ax+7,440),(90,100,120),2)
        for y in (138,196,348,406):
            outer=y in (138,406); lit=on and outer
            r((ax-64,y,ax+64,y+52),AC if lit else (90,100,120),12)
            if lit:
                for q in range(-48,49,24): d.line([v*2 for v in (ax+q-10,y+4,ax+q+10,y+48)],fill=BG,width=8); d.line([v*2 for v in (ax+q+10,y+4,ax+q-10,y+48)],fill=BG,width=8)
    im=im.resize((W,PH),Image.LANCZOS); d=ImageDraw.Draw(im); title(d,p["title"]); d.text((235,480),"STEER",font=F("Bold",34),fill=MU,anchor="mm"); d.text((775,480),"DRIVE",font=F("Bold",34),fill=AC,anchor="mm")
    a=ease(u,p.get("t",.6)+.3); d.text((540,552),p["foot"],font=fit(p["foot"],"Black",50,960),fill=mix(BG,TX,a),anchor="mm"); return im
def P_extend(p,u,s):       # rows [[label, old, new, t]]: a clock bar that grows from old to new hours
    im,d=base(); title(d,p["title"]); mx=p.get("max",16); X=lambda h:60+820*h/mx
    for i,(lab,old,new,t_) in enumerate(p["rows"]):
        y=100+i*200; d.text((60,y+20),lab,font=F("SemiBold",44),fill=TX,anchor="lm"); d.rounded_rectangle((60,y+60,X(old),y+140),16,fill=(84,98,130)); d.text((X(old)-24,y+100),f"{old} h",font=F("Black",52),fill=TX,anchor="rm")
        e=ease(u,t_,.7)
        if e>0: d.rounded_rectangle((X(old)+8,y+60,X(old)+8+max(4,(X(new)-X(old))*e),y+140),12,fill=AC)
        if e>.8: d.text(((X(old)+X(new))/2+8,y+100),f"+{new-old}",font=F("Black",52),fill=BG,anchor="mm"); d.text((X(new)+28,y+100),str(new),font=F("Black",72),fill=AC,anchor="lm")
    if p.get("foot"): d.text((60,540),p["foot"],font=fit(p["foot"],"Bold",44,960),fill=MU,anchor="lm")
    return im
def P_alert(p,u,s):        # big headline + an incoming (grey, left) message marked as an example
    im,d=base(); [d.text((60,62+j*86),l,font=fit(l,"Black",76,940),fill=AC if j else TX,anchor="lm") for j,l in enumerate(p["head"])]; ls=p["text"].split("|"); h=len(ls)*58+50; y=220
    d.rounded_rectangle((44,y,960,y+h),36,fill=(228,231,236)); d.polygon([(80,y+h-46),(20,y+h),(120,y+h-6)],fill=(228,231,236))
    for j,l in enumerate(ls): d.text((84,y+54+j*58),l,font=fit(l,"SemiBold",44,840),fill=(28,32,44),anchor="lm")
    d.text((60,y+h+44),p["foot"],font=F("Medium",34),fill=MU,anchor="lm"); return im
def P_road(p,u,s):         # warning triangles seen from above; mode two|div|hill, tri = [[x,label,t]] (x in panel px, not to scale)
    im,d=base(); title(d,p["title"]); m=p.get("mode","two"); tx0,tx1=p.get("truck",[620,900])
    d.rectangle((0,150,W,330),fill=(52,58,70)); d.rectangle((0,330,W,430),fill=(78,74,66)); d.line((0,330,W,330),fill=TX,width=6)
    for x in range(20,W,110): d.line((x,240,x+60,240),fill=(200,200,205) if m=="div" else (255,196,40),width=8)
    d.text((40,190),"TRAFFIC IN YOUR LANE  \u2192",font=F("Bold",30),fill=MU,anchor="lm")
    if m=="hill": d.polygon([(40,150),(200,82),(360,150)],fill=(96,120,92)); d.text((200,130),"HILL / CURVE",font=F("Bold",30),fill=TX,anchor="mm")
    d.rounded_rectangle((tx0,345,tx1-80,410),8,fill=(225,228,235)); d.rounded_rectangle((tx1-72,345,tx1,410),16,fill=AC); d.text(((tx0+tx1-80)/2,378),"YOUR TRUCK",font=fit("YOUR TRUCK","Black",34,tx1-tx0-96),fill=BG,anchor="mm")
    if u>0 and int(u*3)%2==0: [d.ellipse((x-9,y-9,x+9,y+9),fill=(255,150,20)) for x in (tx0,tx1) for y in (345,410)]
    for x,y in p.get("grey",[]): d.polygon([(x,y-34),(x-34,y+26),(x+34,y+26)],fill=(120,126,138))
    for x,lab,t_,y in p["tri"]:
        a=ease(u,t_,.3)
        if a<=0: continue
        r=34*(1+.6*(1-a)); d.polygon([(x,y-r),(x-r,y+r*.75),(x+r,y+r*.75)],fill=RED); d.polygon([(x,y-r*.4),(x-r*.42,y+r*.42),(x+r*.42,y+r*.42)],fill=(255,235,230))
        f=F("Black",44); w=f.getlength(lab)/2+18; lx=min(max(x,w+10),W-w-10); ly=236 if y<330 else 476; d.rounded_rectangle((lx-w,ly-32,lx+w,ly+32),14,fill=mix(BG,AC,a)); d.text((lx,ly),lab,font=f,fill=BG,anchor="mm")
        if y>=330: d.line((x,y+30,lx,444),fill=mix(BG,AC,a),width=4)
    a=ease(u,p.get("ft",.8)); d.text((540,556),p["foot"],font=fit(p["foot"],"Bold",40,980),fill=mix(BG,TX,a),anchor="mm"); return im
def P_carry(p,u,s):        # driver walks back holding the triangle toward oncoming traffic
    im,d=base(); title(d,p["title"]); d.rectangle((0,400,W,430),fill=(78,74,66))
    d.rounded_rectangle((40,190,250,370),18,fill=(150,160,180)); d.rounded_rectangle((180,210,244,285),10,fill=BG); [d.ellipse((x-34,340,x+34,408),fill=(40,44,56),outline=TX,width=5) for x in (90,200)]
    d.polygon([(290,252),(360,280),(290,308)],fill=TX); d.text((145,150),"ONCOMING",font=F("Bold",34),fill=MU,anchor="mm")
    y=270; d.polygon([(560,y-86),(484,y+50),(636,y+50)],fill=RED); d.polygon([(560,y-36),(524,y+26),(596,y+26)],fill=(255,235,230))
    d.ellipse((730,130,810,210),fill=(236,200,170)); d.rounded_rectangle((726,215,814,330),24,fill=(190,230,40)); d.line((726,292,814,292),fill=TX,width=10); d.line((740,240,640,270),fill=(190,230,40),width=26)
    d.line((750,325,725,400),fill=(70,90,130),width=30); d.line((790,325,820,400),fill=(70,90,130),width=30)
    d.text((880,150),"YOU",font=F("Bold",34),fill=MU,anchor="mm"); a=ease(u,p.get("t",.8))
    [d.text((540,480+j*62),l,font=fit(l,"Bold",50,980),fill=mix(BG,TX,a),anchor="mm") for j,l in enumerate(p["foot"].split("|"))]; return im
def P_tread(p,u,s):        # tire tread cross-section: grooves with a depth arrow and a wear bar that must not be measured
    im,d=base(); title(d,p["title"]); R=(62,66,76); top,bot=190,330
    d.rounded_rectangle((40,top,1040,460),18,fill=R)
    for x in (250,700,920): d.rectangle((x-55,top,x+55,bot),fill=BG)
    d.rectangle((645,bot-34,755,bot),fill=(105,110,124))
    a=ease(u,p.get("t",.4))
    if a>0:
        x=250; y1=top+(bot-top)*a; d.line((x,top,x,y1),fill=AC,width=12); d.polygon([(x-20,y1-26),(x+20,y1-26),(x,y1)],fill=AC); d.line((x-55,top,x+55,top),fill=AC,width=6)
        d.text((250,130),"MEASURE HERE",font=F("Black",40),fill=mix(BG,AC,a),anchor="mm"); d.text((250,386),"major groove",font=F("Bold",36),fill=mix(R,TX,a),anchor="mm")
    a=ease(u,p.get("tb",1.6))
    if a>0:
        x,y=700,bot-70; [d.line((x-34,y+k*34,x+34,y-k*34),fill=RED,width=14) for k in (1,-1)]; d.text((730,130),"NOT ON THE BAR",font=F("Black",40),fill=mix(BG,RED,a),anchor="mm"); d.text((700,386),"tie bar",font=F("Bold",36),fill=mix(R,TX,a),anchor="mm")
    d.text((540,530),p["foot"],font=fit(p["foot"],"Bold",44,980),fill=TX,anchor="mm"); return im
def P_straps(p,u,s):       # rear view of a flatbed: strap over to the other side counts 100%, the two other routes count 50%
    im,d=base(); title(d,p["title"])
    cases=[("100%",["Over, to the","other side"],p.get("t1",.3)),("50%",["Trailer to an","anchor on load"],p.get("t2",1.5)),("50%",["Over, back to","the same side"],p.get("t3",2.2))]
    for k_,(pct,cap_,t_) in enumerate(cases):
        a=ease(u,t_,.35); x=30+k_*345
        if a<=0: continue
        d.rounded_rectangle((x,80,x+330,590),24,fill=mix(BG,CARD,a)); deck=330; c=x+165; col=mix(CARD,AC,a)
        d.rectangle((c-70,200,c+70,deck),fill=(72,112,92),outline=TX,width=3)
        d.rectangle((c-135,deck,c+135,deck+24),fill=(150,160,180))
        for wx in (-125,-85,50,90): d.rounded_rectangle((c+wx,deck+30,c+wx+35,deck+100),8,fill=(80,88,106),outline=MU,width=2)
        if k_==0: d.line([(c-128,deck),(c-72,196),(c+72,196),(c+128,deck)],fill=col,width=12,joint="curve")
        elif k_==1: d.line((c-128,deck,c-68,240),fill=col,width=12); d.ellipse((c-82,226,c-54,254),fill=TX)
        else: d.line([(c-132,deck),(c-72,196),(c+72,196),(c+76,226),(c-66,216),(c-104,deck)],fill=col,width=10,joint="curve")
        d.text((c-105,456),"L",font=F("Bold",32),fill=MU,anchor="mm"); d.text((c+105,456),"R",font=F("Bold",32),fill=MU,anchor="mm")
        d.text((c,135),pct,font=F("Black",70),fill=mix(BG,AC,a),anchor="mm")
        [d.text((c,506+j*44),l,font=fit(l,"SemiBold",34,306),fill=mix(BG,TX,a),anchor="mm") for j,l in enumerate(cap_)]
    return im
PAN={k_[2:]:v for k_,v in list(globals().items()) if k_.startswith("P_")}
def tr(o,s):               # "s2" or "s2+0.5" in any time field = start of sentence 2 of the line
    if isinstance(o,str) and re.fullmatch(r"s\d+([+-][\d.]+)?",o): m=re.match(r"s(\d+)(.*)",o); return s[min(int(m[1])-1,len(s)-1)]+float(m[2] or 0)
    return [tr(x,s) for x in o] if isinstance(o,list) else {a:tr(b_,s) for a,b_ in o.items()} if isinstance(o,dict) else o
for a,b,L in sc:
    L["panel"]=tr(L["panel"],L["_s"]); 
    for x in L["panel"].get("at",[]): x>0 and put(fx,a+x,tick,.28)
    if L.get("hit") is not None: put(fx,a+tr(L["hit"],L["_s"]),hit,.7)
env=np.convolve(np.abs(vo)[::48],np.ones(300)/300,"same"); env=np.clip(env/(env.max()*.25),0,1); env=np.interp(np.arange(n),np.arange(len(env))*48,np.convolve(env,np.ones(200)/200,"same")); tg=str(os.getpid())
sf.write(f"/tmp/uv{tg}.wav",vo/np.abs(vo).max(),SR); sf.write(f"/tmp/ub{tg}.wav",(spec.get("mv",.26)*mu*(1-.5*env)+fx[:n])*np.minimum(1,(DUR-np.arange(n)/SR)/.8),SR)
# ---- picture
class Clip:
    def __init__(s,c,dur):
        s.c=c; sw,sh=map(int,subprocess.check_output(["ffprobe","-v","error","-select_streams","v","-show_entries","stream=width,height","-of","csv=p=0",f"{CL}/{c['id']}.mp4"]).decode().strip().strip(",").split(",")[:2]); s.z=min(1.8,max(c.get("z",[1,1.05]))); f=max(W/sw,FT/sh)*s.z; s.w,s.h=int(np.ceil(sw*f/2)*2),int(np.ceil(sh*f/2)*2)
        s.p=subprocess.Popen(["ffmpeg","-loglevel","error","-ss",str(c["t"]),"-t",str(dur+.5),"-i",f"{CL}/{c['id']}.mp4","-vf",f"fps={FPS},scale={s.w}:{s.h}:flags=bicubic"+(",hflip" if c.get("flip") else ""),"-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE); s.bad=0; s.last=np.zeros((s.h,s.w,3),np.uint8)
    def frame(s,u):
        r=s.p.stdout.read(s.w*s.h*3)
        if len(r)==s.w*s.h*3: s.last=np.frombuffer(r,np.uint8).reshape(s.h,s.w,3)
        else: s.bad+=1
        z=s.c.get("z",[1,1.05]); z=min(s.z,z[0]+(z[1]-z[0])*u); cx=s.c.get("cx",[.5,.5]); cx=cx[0]+(cx[-1]-cx[0])*u; k_=s.z/z; cw,ch=W*k_,FT*k_; X=np.clip(cx*s.w,cw/2,s.w-cw/2)-cw/2; Y=np.clip(s.c.get("cy",.5)*s.h,ch/2,s.h-ch/2)-ch/2
        im=cv2.warpAffine(s.last,np.float32([[1/k_,0,-X/k_],[0,1/k_,-Y/k_]]),(W,FT),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); g=s.c.get("g",1); return im if g==1 else cv2.LUT(im,(255*(np.arange(256)/255)**(1/g)).astype(np.uint8))
def cap(ws):
    im=Image.new("RGB",(W,BAND),BG); d=ImageDraw.Draw(im); s=" ".join(ws).replace("*",""); f=fit(s,"Bold",66,980); sp=f.getlength(" "); x=(W-sum(f.getlength(w.replace("*","")) for w in ws)-sp*(len(ws)-1))/2
    for w in ws: q_=w.replace("*",""); d.text((x,BAND/2),q_,font=f,fill=AC if "*" in w else TX,anchor="lm"); x+=f.getlength(q_)+sp
    return np.asarray(im)
CP=[(a,b,cap(c)) for a,b,c in caps]
frame0=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(frame0); d.text((540,1622),"@trucking_news_today",font=F("SemiBold",32),fill=MU,anchor="mm"); base0=np.asarray(frame0)
tf=F("Black",38); tw=int(tf.getlength(spec["tag"]))+56; tag=Image.new("RGB",(tw,68),AC); ImageDraw.Draw(tag).text((tw/2,34),spec["tag"],font=tf,fill=BG,anchor="mm"); tag=np.asarray(tag)
def src(s): im=Image.new("RGB",(W,46),BG); ImageDraw.Draw(im).text((540,23),s,font=fit(s,"Medium",36,1000),fill=(200,208,222),anchor="mm"); return np.asarray(im)
enc=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-i",f"/tmp/uv{tg}.wav","-i",f"/tmp/ub{tg}.wav","-filter_complex","[1:a]highpass=f=80,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1:g=2,acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=1.6[v];[v][2:a]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5[a]","-map","0:v","-map","[a]","-c:v","libx264","-preset","veryfast","-crf","20","-maxrate","8M","-bufsize","16M","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-ar","48000","-movflags","+faststart","-t",f"{DUR:.3f}",OUT],stdin=subprocess.PIPE)
sh=[]
for a,b,L in sc:
    ws=sum(c.get("w",1) for c in L["clips"]); t=a
    for c in L["clips"]: dt=(b-a)*c.get("w",1)/ws; sh.append([t,t+dt,c]); t+=dt
cur=-1; clip=None; last=None; lp_=None; SC=[src(L.get("src","")) for _,_,L in sc]
for i in range(int(DUR*FPS)):
    t=(i+.5)/FPS; j=next((x for x,s_ in enumerate(sh) if t<s_[1]),len(sh)-1)
    if j!=cur:
        if clip: clip.p.kill(); clip.bad>2 and print("WARNING clip too short",clip.c["id"],clip.bad)
        cur=j; clip=Clip(sh[j][2],sh[j][1]-sh[j][0])
    e=next((x for x,s_ in enumerate(sc) if t<s_[1]),len(sc)-1); a,b,L=sc[e]; im=base0.copy(); im[:FT]=clip.frame(min(1,(t-sh[j][0])/(sh[j][1]-sh[j][0]))); im[FT-6:FT]=AC; im[120:188,44:44+tw]=tag
    im[FT:FT+BAND]=next((q_ for ca,cb,q_ in CP if ca<=t<cb),base0[:BAND]); u=t-a+(1 if i<3 and e==0 else 0); im[PY:PY+PH]=np.asarray(PAN[L["panel"]["type"]](L["panel"],u,L["_s"])); im[1548:1594]=SC[e]
    if clip.c.get("label"): q_=src(clip.c["label"]); im[FT-70:FT-24,620:1040]=q_[:,330:750]
    if DUR-t<.3: im=(im*((DUR-t)/.3)).astype(np.uint8)
    enc.stdin.write(im.tobytes())
clip.p.kill(); clip.bad>2 and print("WARNING clip too short",clip.c["id"],clip.bad); enc.stdin.close(); assert enc.wait()==0; print("ok",OUT)
