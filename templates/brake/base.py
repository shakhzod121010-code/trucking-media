import subprocess, sys, wave, math, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
W,H,FPS,DUR=1080,1920,30,14.0
def F(s,w="Black"): return ImageFont.truetype(f"/usr/share/fonts/opentype/inter/InterDisplay-{w}.otf",s)
def clamp(x,a=0,b=1): return max(a,min(b,x))
def sm(a,b,t): x=clamp((t-a)/(b-a)); return x*x*(3-2*x)
def lerp(a,b,x): return a+(b-a)*x
# ---- tiny 3D engine (x right, y up, z forward, metres)
class Cam:
    def __init__(s,pos,tgt,f):
        s.p=np.array(pos,float); fw=np.array(tgt,float)-s.p; fw/=np.linalg.norm(fw)
        up=np.array((0,1,0.0)) if abs(fw[1])<0.97 else np.array((0,0,1.0))
        r=np.cross(up,fw); r/=np.linalg.norm(r); u=np.cross(fw,r)
        s.M=np.array((r,u,fw)); s.f=f
    def cam(s,P): return (np.asarray(P,float)-s.p)@s.M.T
    def scr(s,c): return np.stack((W/2+s.f*c[:,0]/c[:,2], H*0.52-s.f*c[:,1]/c[:,2]),1)
def clip(c,near=0.4):
    out=[]
    for i in range(len(c)):
        a,b=c[i],c[(i+1)%len(c)]; ia,ib=a[2]>near,b[2]>near
        if ia: out.append(a)
        if ia!=ib: out.append(a+(b-a)*(near-a[2])/(b[2]-a[2]))
    return np.array(out)
def poly(img,cam,pts,col):
    c=clip(cam.cam(pts))
    if len(c)<3: return
    q=np.clip(cam.scr(c),-200000,200000)
    cv2.fillConvexPoly(img,(q*8).astype(np.int32),col,cv2.LINE_AA,3)
LIGHT=np.array((-0.4,0.8,-0.45)); LIGHT/=np.linalg.norm(LIGHT)
def box(faces,x0,x1,y0,y1,z0,z1,col,glow=False):
    v=lambda x,y,z:(x,y,z)
    for pts,n in (([v(x0,y0,z0),v(x1,y0,z0),v(x1,y1,z0),v(x0,y1,z0)],(0,0,-1)),([v(x0,y0,z1),v(x1,y0,z1),v(x1,y1,z1),v(x0,y1,z1)],(0,0,1)),
        ([v(x0,y0,z0),v(x0,y0,z1),v(x0,y1,z1),v(x0,y1,z0)],(-1,0,0)),([v(x1,y0,z0),v(x1,y0,z1),v(x1,y1,z1),v(x1,y1,z0)],(1,0,0)),
        ([v(x0,y1,z0),v(x1,y1,z0),v(x1,y1,z1),v(x0,y1,z1)],(0,1,0))):
        k=1.0 if glow else 0.55+0.5*max(0,float(np.dot(n,LIGHT)))
        faces.append((np.array(pts,float),np.array(n,float),tuple(min(255,int(c*k)) for c in col),glow))
def wheel(faces,x,z,r,wd):
    a=np.linspace(0,2*np.pi,15)[:-1]
    for sx,n in ((x-wd/2,-1),(x+wd/2,1)):
        faces.append((np.array([(sx,r+r*math.sin(t),z+r*math.cos(t)) for t in a]),np.array((n,0,0.)),(24,24,28),False))
        faces.append((np.array([(sx+n*0.02,r+0.45*r*math.sin(t),z+0.45*r*math.cos(t)) for t in a]),np.array((n,0,0.)),(165,170,180),False))
    for i in range(14):
        t,u=a[i],a[(i+1)%14]
        faces.append((np.array([(x-wd/2,r+r*math.sin(t),z+r*math.cos(t)),(x+wd/2,r+r*math.sin(t),z+r*math.cos(t)),(x+wd/2,r+r*math.sin(u),z+r*math.cos(u)),(x-wd/2,r+r*math.sin(u),z+r*math.cos(u))]),
            np.array((0,math.sin((t+u)/2),math.cos((t+u)/2))),(32,32,36),False))
def truck(z,brake,pitch=0):   # z = front bumper
    under=[];body=[]
    for dz in (-1.2,-4.2,-5.6,-14.2,-15.6):
        for x in (-1.05,1.05): wheel(under,x,z+dz,0.55,0.45)
    box(under,-0.8,0.8,0.6,1.05,z-16.3,z-0.6,(45,48,56))
    box(body,-1.28,1.28,1.35,4.1,z-16.5,z-4.7,(238,240,244))                # trailer
    box(body,-1.3,1.3,1.75,2.15,z-16.52,z-4.68,(255,184,0))                 # stripe
    box(body,-1.2,1.2,0.9,3.5,z-4.2,z-2.0,(24,92,190))                      # cab
    box(body,-1.15,1.15,3.5,3.95,z-4.1,z-2.6,(24,92,190))
    box(body,-1.05,1.05,0.9,2.1,z-2.0,z-0.3,(24,92,190))                    # hood
    box(body,-1.06,1.06,2.3,3.2,z-2.0,z-1.96,(130,190,230))                 # glass
    box(body,-1.2,1.2,0.6,1.0,z-0.35,z,(200,205,215))                       # bumper
    for x in (-0.85,0.6):
        box(body,x,x+0.25,1.3,1.55,z-0.3,z-0.27,(255,250,200),True)
        box(body,x,x+0.25,1.0,1.3,z-16.56,z-16.5,(255,30,20) if brake else (110,20,20),True)
    return [under,body]
def car(x,z,yaw,brake):       # z = rear bumper
    under=[];body=[]
    for dz in (0.8,3.5):
        for sx in (-0.85,0.85): wheel(under,sx,dz,0.36,0.26)
    red=(222,32,38)
    box(body,-0.95,0.95,0.38,1.02,0,4.4,red); box(body,-0.82,0.82,1.02,1.55,0.9,2.9,red)
    box(body,-0.78,0.78,1.08,1.48,0.87,0.9,(40,55,80))
    for sx in (-0.83,0.81): box(body,sx,sx+0.02,1.08,1.48,1.05,2.75,(60,85,120))
    for sx in (-0.85,0.45): box(body,sx,sx+0.4,0.72,0.95,-0.04,0,(255,40,25) if brake else (120,18,18),True)
    c,s=math.cos(yaw),math.sin(yaw)
    def tr(g):
        out=[]
        for p,n,col,gl in g:
            px=p[:,0]; pz=p[:,2]-2.2
            q=np.stack((px*c+pz*s+x, p[:,1], -px*s+pz*c+z+2.2),1)
            out.append((q,np.array((n[0]*c+n[2]*s,n[1],-n[0]*s+n[2]*c)),col,gl))
        return out
    return [tr(under),tr(body)]
def draw_groups(img,cam,objs):
    objs=sorted(objs,key=lambda o:-np.linalg.norm(np.mean([f[0].mean(0) for g in o for f in g],0)-cam.p))
    for obj in objs:
        for grp in obj:
            vis=[f for f in grp if np.dot(f[1],cam.p-f[0].mean(0))>0]
            vis.sort(key=lambda f:-np.linalg.norm(f[0].mean(0)-cam.p))
            for p,n,col,gl in vis: poly(img,cam,p,col)
def scene(cam,scroll,truckz,brake,carx,carz,caryaw,carbrake,fields=None):
    img=np.zeros((H,W,3),np.uint8)
    hz=cam.p+np.array((cam.M[2,0],0,cam.M[2,2]))*5000
    hy=cam.scr(cam.cam([(hz[0],cam.p[1],hz[2])]))[0,1]; hy=int(np.clip(hy,-2000,H)) if cam.M[2,1]>-0.9 else 0
    top=np.array((36,48,92.)); bot=np.array((255,150,90.))
    if hy>0:
        g=np.linspace(0,1,hy)[:,None]**1.6; img[:hy]=(top+(bot-top)*g)[:,None,:].astype(np.uint8)
    img[max(0,hy):]=(58,96,62)
    z0=cam.p[2]
    def q(x0,x1,a,b,col,y=0): poly(img,cam,[(x0,y,a),(x1,y,a),(x1,y,b),(x0,y,b)],col)
    for k in range(-6,40):     # ground bands, road, lane marks
        a=math.floor((z0+scroll)/12)*12+k*12-scroll
        if k%2: q(-300,300,a,a+12,(50,86,54))
    q(-6.2,6.2,z0-100,z0+900,(62,64,72))
    for x in (-5.7,5.6): q(x,x+0.15,z0-100,z0+900,(240,240,240))
    for k in range(-12,70):
        a=math.floor((z0+scroll)/9)*9+k*9-scroll
        q(-1.95,-1.78,a,a+3.5,(255,205,30))
    if fields:
        for i,(a,col) in enumerate(((fields[0],(38,150,70)),(fields[0]+91.4,(30,128,58)))):
            q(-5.6,5.6,a,a+91.0,col,0.01)
            for j in range(0,11): q(-5.6,5.6,a+j*9.1,a+j*9.1+0.5,(235,245,235),0.02)
    poles=[]
    for k in range(-3,22):
        a=math.floor((z0+scroll)/18)*18+k*18-scroll
        if cam.M[2,1]<-0.9 and abs(a-z0)>90: continue
        for x in (-10.5,10.5):
            g=[]; box(g,x-0.2,x+0.2,0,2.2,a-0.2,a+0.2,(92,62,40)); box(g,x-1.3,x+1.3,2.0,4.6,a-1.3,a+1.3,(34,96,58)); poles.append([g])
    draw_groups(img,cam,poles)
    objs=[]
    if truckz is not None: objs.append(truck(truckz,brake))
    if carx is not None: objs.append(car(carx,carz,caryaw,carbrake))
    # soft shadows
    ov=img.copy()
    if truckz is not None: q_=[(-1.5,0.03,truckz-16.8),(1.9,0.03,truckz-16.8),(1.9,0.03,truckz+0.2),(-1.5,0.03,truckz+0.2)]; poly(ov,cam,q_,(20,20,24))
    if carx is not None: poly(ov,cam,[(carx-1,0.03,carz),(carx+1.3,0.03,carz),(carx+1.3,0.03,carz+4.6),(carx-1,0.03,carz+4.6)],(20,20,24))
    img=cv2.addWeighted(ov,0.6,img,0.4,0)
    if truckz is not None and carx is not None and abs(carx)>2.0 and (carx<0)!=(cam.p[0]<0):
        for o in objs[::-1]: draw_groups(img,cam,[o])
    else: draw_groups(img,cam,objs)
    return img
def smoke(img,cam,t,start,z):
    if t<start: return img
    rng=np.random.default_rng(3); ov=img.copy()
    for i in range(46):
        born=start+i*0.03; age=t-born
        if age<0 or age>1.0: continue
        side=1 if i%2 else -1
        p=[(side*1.3+side*age*1.2+rng.uniform(-.3,.3), 0.4+age*1.6, z-rng.choice((1.2,4.9,14.9))-age*5)]
        c=cam.cam(p)
        if c[0,2]<1: continue
        s=cam.scr(c)[0]; r=int(min(260,cam.f*(0.25+age*0.9)/c[0,2]))
        cv2.circle(ov,(int(s[0]),int(s[1])),max(1,r),(212,212,218),-1,cv2.LINE_AA)
    return cv2.addWeighted(ov,0.45,img,0.55,0)
# ---- shots
def dist_scrolled(t): return 27*min(t,4.4)+ (0 if t<4.4 else 0)
def shot(t):
    fx=None; flash=0
    if t<2.6:      # chase: red car overtakes and cuts in
        u=t/2.6
        carz=lerp(-13,9,sm(0,1.9,t)); carx=lerp(-3.7,0,sm(1.1,2.1,t)); yaw=0.28*math.sin(math.pi*sm(1.1,2.1,t))
        cam=Cam((lerp(-9,-6.5,u),lerp(9,7.5,u),-31+3*u),(-1.3,1.4,0),1500)
        img=scene(cam,27*t,0,False,carx,carz,yaw,t>2.35)
    elif t<4.8:    # low side angle: car brakes, truck slams brakes
        u=t-2.6
        gap=lerp(8.5,3.2,sm(0,2.2,u)); sc=27*2.6+27*u-4.5*u*u
        cam=Cam((-10+u*0.6,3.2,17-u*0.5),(0,1.4,lerp(3.2,1.2,u/2.2)),1500)
        img=scene(cam,sc,0,u>0.25,0,gap,0,True)
        img=smoke(img,cam,t,2.95,0)
    elif t<8.6:    # top view: two football fields
        u=t-4.8
        r=sm(0,2.8,u)
        cam=Cam((lerp(9,6,r),lerp(12,46,r),lerp(-30,-52,r)),(0,0,lerp(14,62,r)),1700)
        img=scene(cam,0,0,True,0,4,0,True,fields=(9.0,) if u>0.3 else None)
    elif t<11.0:   # slow motion close call
        u=t-8.6
        gap=lerp(2.6,0.55,sm(0,1.9,u))
        cam=Cam((lerp(12,9.5,u/2.4),lerp(3.6,2.8,u/2.4),lerp(10,8,u/2.4)),(0,1.5,1.0),1500)
        img=scene(cam,4*u-0.8*u*u,0,True,0,gap,0,True)
        img=smoke(img,cam,8.6+u*0.3,8.0,0)
    else:          # hero end: truck drives on, camera orbits
        u=t-11.0
        cam=Cam((lerp(-9,-6,u/3),lerp(3.0,4.5,u/3),lerp(10,15,u/3)),(0,2.0,-5),1200)
        img=scene(cam,20*u,0,False,None,0,0,False)
        img=(img*0.55).astype(np.uint8)
    # shake + impact
    amp=0
    for a,b,m in ((2.95,3.9,30),(1.9,2.3,10),(8.6,9.0,12)):
        if a<=t<b: amp=m*(1-(t-a)/(b-a))
    z=1.0
    for c in (0,2.6,4.8,8.6,11.0):
        if c<=t<c+0.3: z=1+0.14*(1-(t-c)/0.3)**2
    if amp or z>1:
        z=max(z,1+amp/300)
        M=np.float32([[z,0,(1-z)*W/2+amp*math.sin(t*91)],[0,z,(1-z)*H/2+amp*math.cos(t*73)]])
        img=cv2.warpAffine(img,M,(W,H),borderMode=cv2.BORDER_REFLECT)
    return img
def caption(d,y,lines,t0,t,size=96,cols=None):
    for i,s in enumerate(lines):
        a=t-t0-i*0.14
        if a<0: continue
        k=1+0.35*max(0,1-a/0.18)
        f=F(int(size*k)); col=(cols or ["white"]*len(lines))[i]
        assert F(size).getlength(s)<=980,s
        d.text((540,y+i*size*1.12),s,font=f,fill=col,anchor="mm",stroke_width=10,stroke_fill=(8,8,12))
Y=(255,206,0); R=(255,66,56)
def frame(t):
    im=Image.fromarray(shot(t)); d=ImageDraw.Draw(im)
    if t<1.2: caption(d,400,["WATCH THE","RED CAR"],-1,t,120,["white",R])
    elif t<2.6: caption(d,400,["IT CUTS IN…"],1.2,t,110)
    elif t<4.8: caption(d,400,["…AND BRAKES!"],2.65,t,116,[R])
    elif t<6.6: caption(d,330,["THE TRUCK CAN'T","STOP LIKE YOU"],4.9,t,92,["white",Y])
    elif t<8.6:
        caption(d,330,["IT NEEDS ALMOST","2 FOOTBALL FIELDS"],6.6,t,96,["white",Y])
        d.text((540,1580),"Loaded truck, good conditions, highway speed. Source: FMCSA",font=F(29,"Bold"),fill="white",anchor="mm",stroke_width=5,stroke_fill=(8,8,12))
    elif t<11.0:
        caption(d,400,["THIS CLOSE."],8.7,t,136,[Y])
        d.text((540,520),"SLOW MOTION",font=F(40,"Bold"),fill="white",anchor="mm",stroke_width=5,stroke_fill=(8,8,12))
        d.text((540,1520),"Animation",font=F(30,"Bold"),fill="white",anchor="mm",stroke_width=5,stroke_fill=(8,8,12))
    else:
        caption(d,620,["DON'T CUT","OFF A TRUCK."],11.0,t,128,["white",Y])
        caption(d,1020,["Send this to someone","who does it 👀".replace(" 👀","")],11.7,t,60)
        caption(d,1300,["@trucking_news_today"],12.2,t,58,[Y])
    a=np.asarray(im)
    for c in (2.6,4.8,8.6,11.0):
        if c<=t<c+0.1: a=cv2.addWeighted(a,1-(0.7*(1-(t-c)/0.1)),np.full_like(a,255),0.7*(1-(t-c)/0.1),0)
    return a
def music(path):
    sr=44100; n=int(sr*DUR); x=np.zeros(n); rng=np.random.default_rng(2)
    def tt(l): return np.arange(int(sr*l))/sr
    def add(t,s):
        i=int(t*sr); s=s[:max(0,n-i)]; x[i:i+len(s)]+=s
    def noise(l,k): return np.convolve(rng.standard_normal(int(sr*l)),np.ones(k)/k,"same")
    # engine
    s=tt(DUR); eng=(np.sin(2*np.pi*48*s)+0.6*np.sin(2*np.pi*96*s)+0.3*np.sin(2*np.pi*144*s))*(1+0.4*np.sin(2*np.pi*11*s))
    g=np.where((s>8.6)&(s<11),0.04,0.09); x+=eng*g
    # drive beat
    b=60/128; t=0.0
    while t<DUR:
        if not 8.5<t<11:
            k=tt(0.22); add(t,0.6*np.sin(2*np.pi*(48*k+55*(1-np.exp(-k*32))/32))*np.exp(-k*14))
            h=tt(0.05); add(t+b/2,0.07*np.diff(rng.standard_normal(len(h)+1))*np.exp(-h*80))
        t+=b
    for c in (2.6,4.8,8.6,11.0):     # whoosh into each cut, hit on it
        w=noise(0.35,5); add(c-0.33,0.5*w*np.linspace(0,1,len(w))**3)
        k=tt(0.6); add(c,0.9*np.sin(2*np.pi*(40*k+40*(1-np.exp(-k*12))/12))*np.exp(-k*6))
    for f0 in (311,370):             # truck horn
        k=tt(0.75); add(2.55,0.16*np.sign(np.sin(2*np.pi*f0*k))*np.minimum(1,k*40)*np.minimum(1,(0.75-k)*12))
    k=tt(1.3); ph=2*np.pi*np.cumsum(1900-500*k+40*np.sin(2*np.pi*31*k))/sr      # tyre screech
    add(2.95,(0.14*np.sin(ph)+0.06*np.sin(2.01*ph)+0.5*noise(1.3,3)*0.25)*np.minimum(1,k*30)*np.minimum(1,(1.3-k)*3))
    for t in (8.9,9.7,10.4):         # heartbeat
        for dt in (0,0.22):
            k=tt(0.2); add(t+dt,0.9*np.sin(2*np.pi*55*k)*np.exp(-k*18))
    x=np.tanh(x*1.1); x*=np.minimum(1,(DUR-np.arange(n)/sr)/0.5); x=x/np.abs(x).max()*0.8
    w=wave.open(path,"wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((x*32767).astype(np.int16).tobytes()); w.close()
os.chdir(os.path.dirname(os.path.abspath(__file__)))
if sys.argv[1]=="check":
    ts=(0.3,1.9,3.4,6.0,8.2,10.2,13.0)
    sheet=Image.new("RGB",(1620,2880),"black")
    for i,t in enumerate(ts): sheet.paste(Image.fromarray(frame(t)).resize((540,960)),((i%3)*540,(i//3)*960))
    sheet.save("sheet.jpg",quality=88)
else:
    music("music.wav")
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1920","-r","30","-i","-","-i","music.wav",
      "-af","loudnorm=I=-14:TP=-1.5","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-ar","48000","-movflags","+faststart","-shortest","tmp.mp4"],stdin=subprocess.PIPE)
    for i in range(int(DUR*FPS)): p.stdin.write(frame(i/FPS).tobytes())
    p.stdin.close(); assert p.wait()==0
    os.rename("tmp.mp4","truck_brake_reel.mp4")
