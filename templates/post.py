import sys, subprocess, math, os
import numpy as np, cv2
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.abspath(os.environ.get("OUT","work"))
src=open(HERE+"/base.py").read().split("os.chdir(")[0]
exec(src)
os.chdir(OUT)
vy,vx=np.mgrid[0:H,0:W].astype(np.float32)
vig=(1-0.28*np.clip(((vx-W/2)/(W*0.75))**2+((vy-H/2)/(H*0.62))**2-0.25,0,1))[...,None]
def shot(t):
    i=min(335,int(t*24+1e-6))
    a=cv2.cvtColor(cv2.imread(f"frames/{i:04d}.jpg"),cv2.COLOR_BGR2RGB)
    a=cv2.resize(a,(W,H),interpolation=cv2.INTER_LANCZOS4)
    a=cv2.addWeighted(a,1.35,cv2.GaussianBlur(a,(0,0),1.6),-0.35,0)
    # grade: teal shadows, warm highlights
    f=a.astype(np.float32); l=(f.mean(2,keepdims=True))/255
    f+=(1-l)**2*np.array((-7,3,10),np.float32)+l**2*np.array((10,3,-9),np.float32)
    bright=cv2.GaussianBlur(np.clip(f-190,0,255),(0,0),14); f=(f+0.55*bright)*vig
    if t>=11: f*=0.62
    img=np.clip(f,0,255).astype(np.uint8)
    amp=0
    for a0,b,m in ((2.95,3.9,30),(1.9,2.3,8),(8.6,9.0,12)):
        if a0<=t<b: amp=m*(1-(t-a0)/(b-a0))
    z=1.0
    for c in (0,2.6,4.8,8.6,11.0):
        if c<=t<c+0.3: z=1+0.12*(1-(t-c)/0.3)**2
    z=max(z,1.0+amp/300)
    if z>1:
        M=np.float32([[z,0,(1-z)*W/2+amp*math.sin(t*91)],[0,z,(1-z)*H/2+amp*math.cos(t*73)]])
        img=cv2.warpAffine(img,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    return img
if sys.argv[1]=="check":
    sheet=Image.new("RGB",(1620,1920))
    for k,t in enumerate((0.3,1.9,3.4,6.0,8.2,10.2)): sheet.paste(Image.fromarray(frame(t)).resize((540,960)),((k%3)*540,(k//3)*960))
    sheet.save("check.jpg",quality=88); Image.fromarray(frame(13.0)).resize((540,960)).save("check_end.jpg")
else:
    music("music.wav")
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1920","-r","24","-i","-","-i","music.wav",
      "-af","loudnorm=I=-14:TP=-1.5","-c:v","libx264","-preset","medium","-crf","19","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-ar","48000","-movflags","+faststart","-shortest","tmp.mp4"],stdin=subprocess.PIPE)
    for i in range(336): p.stdin.write(frame(i/24).tobytes())
    p.stdin.close(); assert p.wait()==0
    os.rename("tmp.mp4","truck_brake_3d.mp4")
