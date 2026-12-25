import bpy, math, random, sys, os, mathutils
OUT=os.path.abspath(os.environ.get('OUT','work')); os.makedirs(OUT+'/frames',exist_ok=True)
V=mathutils.Vector
def clamp(x,a=0,b=1): return max(a,min(b,x))
def sm(a,b,t): x=clamp((t-a)/(b-a)); return x*x*(3-2*x)
def lerp(a,b,x): return a+(b-a)*x
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; C=S.collection
def lin(h):
    return tuple(((int(h[i:i+2],16)/255)/12.92 if int(h[i:i+2],16)/255<=0.04045 else (((int(h[i:i+2],16)/255)+0.055)/1.055)**2.4) for i in (0,2,4))+(1,)
def mat(name,h,rough=0.5,metal=0.0,emit=0.0,coat=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=lin(h); b.inputs["Roughness"].default_value=rough; b.inputs["Metallic"].default_value=metal
    b.inputs["Coat Weight"].default_value=coat
    if emit: b.inputs["Emission Color"].default_value=lin(h); b.inputs["Emission Strength"].default_value=emit
    return m
paint=mat("cab","14468F",0.28,0.35,coat=1); white=mat("trailer","E4E7EC",0.34,0.1,coat=0.4); red=mat("car","D4141C",0.22,0.3,coat=1)
chrome=mat("chrome","D8DDE4",0.16,1); tire=mat("tire","111113",0.85); dark=mat("dark","23262D",0.6); glass=mat("glass","0E1A2B",0.05,0.6,coat=1)
amber=mat("amber","FFB000",0.4,emit=1.5); head=mat("head","FFF2C8",0.3,emit=6)
tail_t=mat("tail_t","FF1808",0.3,emit=0.25); tail_c=mat("tail_c","FF2408",0.3,emit=0.25)
asphalt=mat("asphalt","3A3D44",0.72); paintw=mat("lw","E9E9E4",0.6); painty=mat("ly","F5B81C",0.6); ground=mat("ground","5B5A35",0.95)
pine=mat("pine","1E3D2C",0.9); trunk=mat("trunk","4A3222",0.9); rock=mat("rock","4B4663",0.95)
field1=mat("f1","1F7A3D",0.8); field2=mat("f2","176334",0.8)
def empty(name):
    o=bpy.data.objects.new(name,None); C.objects.link(o); return o
def link(name,me,parent,loc=(0,0,0)):
    o=bpy.data.objects.new(name,me); C.objects.link(o); o.parent=parent; o.location=loc; return o
def box(parent,m,x0,x1,y0,y1,z0,z1,bev=0.06,taper=None):   # y = forward, z = up
    sx,sy,sz=(x1-x0)/2,(y1-y0)/2,(z1-z0)/2
    vs=[(i*sx,j*sy,k*sz) for i in (-1,1) for j in (-1,1) for k in (-1,1)]
    if taper:   # (dx, dy_rear, dy_front) applied to the top face
        vs=[(x*taper[0],y+(taper[1] if y<0 else -taper[2]),z) if z>0 else (x,y,z) for x,y,z in vs]
    fs=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    me=bpy.data.meshes.new("b"); me.from_pydata(vs,[],fs); me.materials.append(m)
    o=link("b",me,parent,((x0+x1)/2,(y0+y1)/2,(z0+z1)/2))
    if bev:
        md=o.modifiers.new("bev","BEVEL"); md.width=min(bev,min(sx,sy,sz)*0.9); md.segments=3
        for p in me.polygons: p.use_smooth=True
        md.harden_normals=True
    return o
def cyl(parent,m,loc,r,d,axis="x",n=28,bev=0.03):
    vs=[];fs=[]
    for s in (-d/2,d/2):
        for i in range(n):
            a=2*math.pi*i/n; u,v=r*math.cos(a),r*math.sin(a)
            vs.append({"x":(s,u,v),"y":(u,s,v),"z":(u,v,s)}[axis])
    for i in range(n): fs.append((i,(i+1)%n,n+(i+1)%n,n+i))
    fs+= [tuple(range(n))[::-1],tuple(range(n,2*n))]
    me=bpy.data.meshes.new("c"); me.from_pydata(vs,[],fs); me.materials.append(m); me.update()
    o=link("c",me,parent,loc)
    if bev: md=o.modifiers.new("bev","BEVEL"); md.width=bev; md.segments=2; md.limit_method="ANGLE"
    return o
wheels=[]
def wheel(parent,x,y,r,w):
    e=empty("wheel"); e.parent=parent; e.location=(x,y,r); wheels.append((e,r))
    s=1 if x>0 else -1
    cyl(e,tire,(0,0,0),r,w,bev=0.09); cyl(e,chrome,(s*(w/2),0,0),r*0.56,0.05); cyl(e,dark,(s*(w/2+0.03),0,0),r*0.36,0.04)
    cyl(e,chrome,(s*(w/2+0.07),0,0),r*0.14,0.08)
    for i in range(8):
        a=i*math.pi/4; cyl(e,chrome,(s*(w/2+0.06),0.27*r*math.cos(a),0.27*r*math.sin(a)),0.028,0.03,n=8,bev=0)
# ---- truck: origin at front bumper
truck=empty("truck")
for y in (-1.25,-4.15,-5.55,-14.2,-15.6):
    for s in (-1,1): wheel(truck,s*1.06,y,0.55,0.46)
box(truck,dark,-0.75,0.75,-16.2,-0.6,0.62,1.05)
box(truck,white,-1.28,1.28,-16.5,-4.75,1.38,4.1,0.1)
for i in range(1,16):   # trailer panel ribs
    y=-16.5+i*(11.75/16)
    for s in (-1,1): box(truck,white,s*1.29-0.012,s*1.29+0.012,y-0.025,y+0.025,1.5,3.98,0.008)
for s in (-1,1):
    box(truck,amber,s*1.3-0.015,s*1.3+0.015,-16.45,-4.8,1.72,1.82,0.005)
    box(truck,chrome,s*1.28-0.03,s*1.28+0.03,-16.5,-4.75,1.36,1.46,0.01)
    box(truck,tire,s*1.05-0.24,s*1.05+0.24,-16.3,-16.25,0.3,1.1,0.01)     # mud flaps
    cyl(truck,chrome,(s*1.02,-2.75,0.95),0.36,1.3,"y")                        # fuel tanks
    cyl(truck,chrome,(s*1.08,-4.35,3.0),0.11,2.6,"z")                          # stacks
    box(truck,chrome,s*1.25-0.14,s*1.25+0.14,-3.75,-2.1,0.55,0.68,0.03)      # steps
    box(truck,chrome,s*1.52-0.09,s*1.52+0.09,-2.15,-2.05,2.35,3.05,0.04)     # mirrors
    box(truck,dark,min(s*1.2,s*1.5),max(s*1.2,s*1.5),-2.11,-2.08,2.7,2.76,0)
    box(truck,paint,s*1.0-0.28,s*1.0+0.28,-1.95,-0.55,1.1,1.35,0.16)          # fenders
box(truck,paint,-1.2,1.2,-4.25,-2.05,1.05,3.35,0.2)                            # cab
box(truck,paint,-1.17,1.17,-4.2,-2.15,3.3,4.0,0.32,taper=(0.9,0,0.7))          # roof fairing
box(truck,paint,-0.86,0.86,-2.15,-0.34,0.95,2.22,0.22,taper=(0.92,0,0.1))       # hood
box(truck,glass,-1.04,1.04,-2.09,-2.025,2.32,3.18,0.03)
box(truck,paint,-0.03,0.03,-2.06,-2.0,2.3,3.2,0.01)
for s in (-1,1): box(truck,glass,s*1.205-0.02,s*1.205+0.02,-3.05,-2.2,2.3,3.1,0.015)
box(truck,chrome,-0.62,0.62,-0.36,-0.3,1.05,2.05,0.03)
for i in range(9): box(truck,dark,-0.56+i*0.14-0.02,-0.56+i*0.14+0.02,-0.31,-0.285,1.12,1.98,0)
box(truck,chrome,-1.22,1.22,-0.4,0.0,0.58,0.98,0.12)
for s in (-1,1):
    box(truck,head,s*0.93-0.15,s*0.93+0.15,-0.5,-0.42,1.22,1.46,0.05)
    box(truck,tail_t,s*0.85-0.16,s*0.85+0.16,-16.58,-16.5,1.02,1.3,0.02)
for x in (-0.8,-0.4,0,0.4,0.8): box(truck,amber,x-0.05,x+0.05,-2.9,-2.78,3.98,4.05,0.015)
# ---- red car: origin at rear bumper
car=empty("car")
for y in (0.85,3.5):
    for s in (-1,1): wheel(car,s*0.84,y,0.37,0.27)
box(car,red,-0.95,0.95,0.0,4.45,0.36,1.0,0.26)
box(car,red,-0.84,0.84,0.75,3.05,0.93,1.55,0.22,taper=(0.82,0.42,0.62))
box(car,glass,-0.85,0.85,0.98,2.82,1.0,1.46,0.06,taper=(0.85,0.36,0.56))
box(car,red,-0.71,0.71,1.22,2.38,1.47,1.57,0.05)
box(car,dark,-0.96,0.96,0.06,4.4,0.34,0.5,0.05)
for s in (-1,1):
    box(car,tail_c,s*0.62-0.22,s*0.62+0.22,-0.04,0.06,0.72,0.9,0.03)
    box(car,head,s*0.62-0.2,s*0.62+0.2,4.4,4.47,0.68,0.82,0.03)
    box(car,red,s*1.02-0.09,s*1.02+0.09,2.75,2.95,1.02,1.16,0.05)
# ---- world
box(None,ground,-600,600,-300,900,-0.6,-0.02,0)
box(None,asphalt,-6.3,6.3,-300,900,-0.3,0.0,0)
for x in (-5.75,5.65): box(None,paintw,x,x+0.14,-300,900,0.0,0.006,0)
scroll=empty("scroll"); random.seed(5)
for k in range(-14,56):
    box(scroll,painty,-1.95,-1.8,k*9,k*9+3.5,0.0,0.008,0)
def cone(r,h,m,n=10):
    vs=[(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n),0) for i in range(n)]+[(0,0,h)]
    me=bpy.data.meshes.new("k"); me.from_pydata(vs,[],[(i,(i+1)%n,n) for i in range(n)]+[tuple(range(n))[::-1]]); me.materials.append(m); return me
tiers=[cone(1.7,2.6,pine),cone(1.35,2.2,pine),cone(0.95,1.9,pine)]
variants=[(random.uniform(-0.5,0.5),random.uniform(0.85,1.3)) for _ in range(6)]   # repeats every 6*18 m
trees=empty("trees")
for k in range(-8,48):
    for side in (-1,1):
        dx,s=variants[(k+(3 if side>0 else 0))%6]
        e=empty("t"); e.parent=trees; e.location=(side*(11+dx*2),k*18+(9 if side>0 else 0),0); e.scale=(s,s,s)
        cyl(e,trunk,(0,0,0.6),0.22,1.2,"z",8,0)
        for me,z in zip(tiers,(0.9,2.1,3.3)): link("tier",me,e,(0,0,z))
random.seed(9)
for i in range(46):
    x=-520+i*23+random.uniform(-10,10); h=random.uniform(30,75)
    link("mt",cone(random.uniform(45,85),h,rock,7),None,(x,820+random.uniform(-60,60),-2))
    y=-200+i*25
    for sx in (-1,1): link("hill",cone(random.uniform(30,60),random.uniform(9,26),rock,8),None,(sx*random.uniform(170,260),y,-2))
fields=empty("fields")
for i,m in enumerate((field1,field2)):
    a=9+i*91.4
    box(fields,m,-5.6,5.6,a,a+91.0,0.0,0.012,0)
    for j in range(11): box(fields,paintw,-5.6,5.6,a+j*9.1,a+j*9.1+0.5,0.0,0.02,0)
def showtree(o,on):
    o.hide_render=not on
    for c in o.children: showtree(c,on)
# smoke
sm_m=bpy.data.materials.new("smoke"); sm_m.use_nodes=True; nt=sm_m.node_tree; nt.nodes.clear()
out=nt.nodes.new("ShaderNodeOutputMaterial"); mix=nt.nodes.new("ShaderNodeMixShader"); tr=nt.nodes.new("ShaderNodeBsdfTransparent"); df=nt.nodes.new("ShaderNodeBsdfDiffuse")
df.inputs["Color"].default_value=(0.6,0.6,0.63,1); lw=nt.nodes.new("ShaderNodeLayerWeight"); mr=nt.nodes.new("ShaderNodeMapRange"); oi=nt.nodes.new("ShaderNodeObjectInfo"); mu=nt.nodes.new("ShaderNodeMath"); mu.operation="MULTIPLY"
lw.inputs["Blend"].default_value=0.5
mr.inputs["From Min"].default_value=0.0; mr.inputs["From Max"].default_value=1.0; mr.inputs["To Min"].default_value=0.85; mr.inputs["To Max"].default_value=0.0
nt.links.new(lw.outputs["Facing"],mr.inputs["Value"]); nt.links.new(mr.outputs[0],mu.inputs[0]); nt.links.new(oi.outputs["Alpha"],mu.inputs[1])
nt.links.new(mu.outputs[0],mix.inputs["Fac"]); nt.links.new(tr.outputs[0],mix.inputs[1]); nt.links.new(df.outputs[0],mix.inputs[2]); nt.links.new(mix.outputs[0],out.inputs["Surface"])
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=1); proto=bpy.context.object; pm=proto.data; pm.materials.append(sm_m)
for p in pm.polygons: p.use_smooth=True
bpy.data.objects.remove(proto)
random.seed(3)
puffs=[]
for i in range(46):
    side=1 if i%2 else -1
    o=link("puff",pm,None); puffs.append((o,i,side,random.uniform(-.3,.3),random.choice((1.25,4.85,14.9))))
def smoke(t,start,z):
    for o,i,side,dx,ax in puffs:
        age=t-(start+i*0.03)
        if age<0 or age>1.0: o.hide_render=True; continue
        o.hide_render=False
        o.location=(side*1.3+side*age*1.2+dx, z-ax-age*5, 0.4+age*1.5)
        r=0.25+age*0.85; o.scale=(r,r,r*0.8); o.color=(1,1,1,(1-age)**0.7)
# light + sky
w=bpy.data.worlds.new("w"); S.world=w; w.use_nodes=True; nt=w.node_tree
bg=nt.nodes["Background"]; tc=nt.nodes.new("ShaderNodeTexCoord"); sp=nt.nodes.new("ShaderNodeSeparateXYZ"); rp=nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(tc.outputs["Generated"],sp.inputs[0]); nt.links.new(sp.outputs["Z"],rp.inputs["Fac"])
el=rp.color_ramp.elements; el[0].position=0.0; el[0].color=lin("FFB070"); el[1].position=1.0; el[1].color=lin("101A38")
for pos,h in ((0.06,"F58E66"),(0.16,"A8668A"),(0.32,"47568F"),(0.6,"223163")):
    e=el.new(pos); e.color=lin(h)
nt.links.new(rp.outputs["Color"],bg.inputs["Color"]); bg.inputs["Strength"].default_value=0.95
def sun(name,h,e,rot,angle):
    l=bpy.data.lights.new(name,"SUN"); l.color=lin(h)[:3]; l.energy=e; l.angle=angle
    o=bpy.data.objects.new(name,l); C.objects.link(o); o.rotation_euler=rot; return o
sun("key","FFB46B",4.2,(math.radians(68),0,math.radians(-52)),math.radians(2))
sun("rim","7FA8FF",1.4,(math.radians(62),0,math.radians(128)),math.radians(6))
sun("fill","B9C8FF",0.55,(math.radians(55),0,math.radians(15)),math.radians(30))
cam=bpy.data.cameras.new("cam"); cam.sensor_fit="HORIZONTAL"; cam.sensor_width=36; cam.clip_end=3000
co=bpy.data.objects.new("cam",cam); C.objects.link(co); S.camera=co
def setcam(p,tgt,f):   # old coords (x, up, forward)
    P=V((p[0],p[2],p[1])); T=V((tgt[0],tgt[2],tgt[1]))
    co.location=P; co.rotation_euler=(T-P).to_track_quat("-Z","Y").to_euler(); cam.lens=f*36/1080; cam.shift_y=0.015
def place(t):
    sc=0; tz=0; brake=False; cx=None; cz=0; yaw=0; cb=False; fl=False; sk=None
    if t<2.6:
        u=t/2.6
        cz=lerp(-13,9,sm(0,1.9,t)); cx=lerp(-3.7,0,sm(1.1,2.1,t)); yaw=0.28*math.sin(math.pi*sm(1.1,2.1,t)); sc=27*t; cb=t>2.35
        setcam((lerp(-9,-6.5,u),lerp(8,6.5,u),-30+3*u),(-0.7,1.5,-1.5),1450)
    elif t<4.8:
        u=t-2.6; cx=0; cz=lerp(8.5,3.2,sm(0,2.2,u)); sc=27*2.6+27*u-4.5*u*u; brake=u>0.25; cb=True; sk=(2.95,0)
        setcam((-10+u*0.6,2.6,17-u*0.5),(0,1.5,lerp(3.0,1.0,u/2.2)),1500)
    elif t<8.6:
        u=t-4.8; r=sm(0,2.8,u); cx=0; cz=4; brake=True; cb=True; fl=u>0.3
        setcam((lerp(9,6,r),lerp(12,44,r),lerp(-30,-52,r)),(0,0,lerp(14,62,r)),1700)
    elif t<11.0:
        u=t-8.6; cx=0; cz=lerp(2.6,0.55,sm(0,1.9,u)); brake=True; cb=True; sc=4*u-0.8*u*u; sk=(8.6+u*0.3-1.0+1.0-0.6,0)
        setcam((lerp(11.5,9,u/2.4),lerp(3.0,2.3,u/2.4),lerp(9.5,7.5,u/2.4)),(0,1.5,0.8),1500)
    else:
        u=t-11.0; sc=20*u
        setcam((lerp(-9,-6,u/3),lerp(2.2,3.6,u/3),lerp(11,16,u/3)),(0,2.3,-5),1250)
    near=8.6<=t<11.0
    for tr_ in trees.children: showtree(tr_, not (near and tr_.location.x>0 and -8<tr_.location.y-sc%108<28))
    truck.location=(0,tz,0)
    showtree(car,cx is not None)
    if cx is not None: car.location=(cx,cz,0); car.rotation_euler=(0,0,-yaw)
    showtree(fields,fl)
    m=sc%108
    scroll.location.y=-m; trees.location.y=-m
    for e,r in wheels: e.rotation_euler.x=-sc/r
    for mm,on in ((tail_t,brake),(tail_c,cb)): mm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value=9 if on else 0.25
    if sk: smoke(t,sk[0],sk[1])
    else: smoke(-99,0,0)
S.render.engine="CYCLES"; cy=S.cycles; cy.device="CPU"; cy.samples=int(os.environ.get("SPP","12")); cy.use_denoising=True; cy.denoiser="OPENIMAGEDENOISE"
cy.max_bounces=4; cy.transparent_max_bounces=24; cy.use_adaptive_sampling=True; cy.adaptive_threshold=0.05
S.render.resolution_x=int(os.environ.get("W","720")); S.render.resolution_y=S.render.resolution_x*16//9
S.render.use_persistent_data=True; S.render.image_settings.file_format="JPEG"; S.render.image_settings.quality=95
S.view_settings.view_transform="AgX"; S.view_settings.look="AgX - Medium High Contrast"; S.view_settings.exposure=0.6
FPS=24
def render(i,path):
    place(i/FPS); S.render.filepath=path; bpy.ops.render.render(write_still=True)
if __name__=="__main__":
    import time
    a=sys.argv[1]
    if a=="test":
        for t in (0.6,3.6,7.4,10.0,12.5):
            s=time.time(); render(int(t*FPS),f"{OUT}/test_{t}.jpg"); print("T",t,round(time.time()-s,1),flush=True)
    else:
        start=time.time()
        for i in range(336):
            p=f"{OUT}/frames/{i:04d}.jpg"
            if os.path.exists(p): continue
            if time.time()-start>560: break
            render(i,p+".tmp.jpg"); os.rename(p+".tmp.jpg",p)
        print("DONE",len([f for f in os.listdir(OUT+"/frames") if f.endswith(".jpg") and "tmp" not in f]))
