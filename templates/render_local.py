# Renders the 3D frames locally on the user's GPU at full 1080x1920.
# Run by render_1080.bat via: blender --background --python render_local.py
import bpy, os, sys, time, traceback
HERE=os.path.dirname(os.path.abspath(__file__))
OUT=os.path.join(HERE,"work"); os.makedirs(os.path.join(OUT,"frames"),exist_ok=True)
os.environ["OUT"]=OUT
def log(m): print(m,flush=True)
try:
    g={"__name__":"scene","__file__":os.path.join(HERE,"scene.py")}
    exec(open(os.path.join(HERE,"scene.py"),encoding="utf-8").read(),g)
    prefs=bpy.context.preferences.addons["cycles"].preferences
    used=None
    for kind in ("OPTIX","CUDA"):
        try: prefs.compute_device_type=kind
        except TypeError: continue
        prefs.get_devices()
        if any(d.type==kind for d in prefs.devices):
            for d in prefs.devices: d.use=(d.type==kind)
            used=kind; break
    S=g["S"]; S.cycles.device="GPU" if used else "CPU"
    log("Render device: "+(used+" GPU" if used else "CPU only"))
    S.render.resolution_x=1080; S.render.resolution_y=1920
    N=336; start=time.time(); done=0
    for i in range(N):
        p=os.path.join(OUT,"frames","%04d.jpg"%i)
        if os.path.exists(p): continue
        g["render"](i,p+".tmp.jpg"); os.replace(p+".tmp.jpg",p); done+=1
        if done==1 or done%20==0:
            el=time.time()-start; log("frame %d/%d  (%.0f min elapsed, ~%.0f min left)"%(i+1,N,el/60,(el/max(done,1))*(N-i-1)/60))
    have=len([f for f in os.listdir(os.path.join(OUT,"frames")) if f.endswith(".jpg")])
    log("FRAMES %d/%d"%(have,N))
    log("DONE" if have==N else "INCOMPLETE - run the file again to continue")
except Exception:
    log("ERROR\n"+traceback.format_exc())
