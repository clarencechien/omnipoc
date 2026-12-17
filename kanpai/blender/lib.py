import bpy, math, mathutils, os
from mathutils import Matrix, Vector
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),"assets")
K=A+"/kenney_furniture/Models/GLTF format/"
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene; s.render.engine="CYCLES"; s.cycles.samples=48; s.cycles.use_denoising=True; s.render.use_persistent_data=True
    try:
        pr=bpy.context.preferences.addons["cycles"].preferences
        for t in ("OPTIX","CUDA"):
            try:
                pr.compute_device_type=t; pr.get_devices()
                if any(d.type==t for d in pr.devices):
                    for d in pr.devices: d.use=(d.type==t)
                    s.cycles.device="GPU"; s.cycles.denoiser="OPENIMAGEDENOISE"; s.cycles.denoising_use_gpu=True; print("GPU",t); break
            except Exception: pass
    except Exception: pass
    s.render.resolution_x=1280; s.render.resolution_y=720
    w=bpy.data.worlds.new("w"); s.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.85,0.88,0.92,1); w.node_tree.nodes["Background"].inputs[1].default_value=0.6
    s.view_settings.view_transform="AgX"; s.view_settings.exposure=-0.3; s.view_settings.look="Medium High Contrast" if False else "None"
def mat(name,rgb,emit=0):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=(*rgb,1); b.inputs["Roughness"].default_value=0.8
    if emit: b.inputs["Emission Color"].default_value=(*rgb,1); b.inputs["Emission Strength"].default_value=emit
    return m
def hexc(h): return tuple(((h>>s)&255)/255 for s in (16,8,0))
def boxo(w,d,h,x,y,z,c,name="box"):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z+h/2)); o=bpy.context.object; o.scale=(w,d,h); o.name=name
    o.data.materials.append(mat("m%06x"%c,hexc(c))); return o
def cylo(r,h,x,y,z,c,emit=0,verts=32):
    bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=h,vertices=verts,location=(x,y,z+h/2)); o=bpy.context.object; o.data.materials.append(mat("c%06x%d"%(c,emit),hexc(c),emit)); return o
def imp(path,x,y,z=0,rot=0,fit=None,axis="z",color=None,dims=None):
    """import glb/gltf, parent to empty, scale so bbox dimension `axis` == fit (metres), base on floor z"""
    before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); new=[o for o in bpy.data.objects if o not in before]
    e=bpy.data.objects.new(os.path.basename(path).split(".")[0],None); bpy.context.scene.collection.objects.link(e)
    for o in new:
        if o.parent is None: o.parent=e
    bpy.context.view_layer.update()
    pts=[o.matrix_world@Vector(c) for o in new if o.type=="MESH" for c in o.bound_box]
    mn=Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts))); mx=Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)))
    dim=mx-mn; s=1.0
    if fit: s=fit/{"x":dim.x,"y":dim.y,"z":dim.z}[axis]
    for o in new:
        if o.parent==e: o.location-= Vector(((mn.x+mx.x)/2,(mn.y+mx.y)/2,mn.z))
    e.scale=(s,s,s) if not dims else (dims[0]/dim.x,dims[1]/dim.y,dims[2]/dim.z)
    e.rotation_euler=(0,0,rot); e.location=(x,y,z)
    if color is not None:
        m=mat("o%06x"%color,hexc(color))
        for o in new:
            if o.type=="MESH": o.data.materials.clear(); o.data.materials.append(m)
    return e
def kenney(name,*a,**k): return imp(K+name+".glb",*a,**k)
# ---------- people (Mixamo Xbot) ----------
def _rot(arm,bone,axis,deg):
    pb=arm.pose.bones["mixamorig:"+bone]; bpy.context.view_layer.update()
    ax=(arm.matrix_world.to_3x3().inverted()@Vector(axis)).normalized()
    head=pb.head.copy(); R=Matrix.Rotation(math.radians(deg),4,ax)
    pb.matrix=Matrix.Translation(head)@R@Matrix.Translation(-head)@pb.matrix; bpy.context.view_layer.update()
def _ev_pts(objs):
    dg=bpy.context.evaluated_depsgraph_get(); pts=[]
    for o in objs:
        if o.type!="MESH": continue
        oe=o.evaluated_get(dg); me=oe.to_mesh(); mw=oe.matrix_world
        pts+=[mw@me.vertices[i].co for i in range(0,len(me.vertices),7)]; oe.to_mesh_clear()
    return pts
ARMF=-1
_PID=0
PEOPLE=[]
IKS=[]
AIMS=[]
def person(x,y,face=0,pose="stand",body=0x24324f,hair=0x222222,hairstyle="short",skin=0xf0c8a0,glasses=False,arms=("down","down"),height=1.72,seat=0.56):
    """face: yaw in degrees (0 = facing -Y i.e. toward a camera at -Y)"""
    global _PID; _PID+=1; pid=_PID; pbefore=set(bpy.data.objects)
    before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=A+"/Xbot.glb"); new=[o for o in bpy.data.objects if o not in before]
    arm=[o for o in new if o.type=="ARMATURE"][0]; root=[o for o in new if o.parent is None][0]
    for o in [o for o in new if o.type=="MESH" and o.parent is None]: bpy.data.objects.remove(o); 
    new=[o for o in bpy.data.objects if o not in before]
    for o in new: o.animation_data_clear()
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
    for o in new:
        if o.type=="MESH":
            o.data.materials.clear(); o.data.materials.append(mat("p%06x"%body,hexc(body)))
    bpy.context.view_layer.update()
    # Mixamo faces +Y after import -> base yaw 180 so face=0 looks toward -Y
    X=(1,0,0); Y=(0,1,0); Z=(0,0,1)
    # arms down from T-pose
    for side,mode in (("Left",arms[0]),("Right",arms[1])):
        a={"down":0,"forward":ARMF*60,"toast":ARMF*125,"up":ARMF*170,"board":ARMF*100}[mode]
        if a: _rot(arm,side+"Arm",X,a)
        if mode=="forward": _rot(arm,side+"ForeArm",X,ARMF*45)
    if pose=="sit":
        for side in ("Left","Right"): _rot(arm,side+"UpLeg",X,-90); _rot(arm,side+"Leg",X,90)
    e=root.matrix_world.to_euler('XYZ'); root.rotation_mode='XYZ'; root.rotation_euler=(e.x,e.y,e.z+math.radians(face))  # Xbot faces -Y at rest; glTF root is quaternion mode
    bpy.context.view_layer.update()
    pts=_ev_pts(new); zmin=min(p.z for p in pts); zmax=max(p.z for p in pts)
    k=height/((zmax-zmin) if pose=="stand" else (zmax-zmin)/0.74)
    root.scale=tuple(v*k for v in root.scale); bpy.context.view_layer.update()
    pts=_ev_pts(new); zmin=min(p.z for p in pts); cx=sum(p.x for p in pts)/len(pts); cy=sum(p.y for p in pts)/len(pts)
    if pose=="sit":  # hips bone over the seat centre, thigh underside resting on the seat top (Kenney chairDesk seat ~0.52 m)
        hb0=arm.matrix_world@arm.pose.bones["mixamorig:Hips"].head; kb=arm.matrix_world@arm.pose.bones["mixamorig:LeftLeg"].head
        lh=arm.matrix_world@arm.pose.bones["mixamorig:LeftUpLeg"].head; mid=(lh+kb)/2
        tz=min(p.z for p in pts if (Vector((p.x,p.y))-Vector((mid.x,mid.y))).length<0.08)
        root.location=(root.location.x+x-hb0.x,root.location.y+y-hb0.y,root.location.z+seat-tz)
    else:
        root.location=(root.location.x+x-cx,root.location.y+y-cy,root.location.z-zmin)
    bpy.context.view_layer.update()
    # true forward from the skeleton: shoulders axis x up (independent of my assumptions)
    P=lambda b: arm.matrix_world@arm.pose.bones["mixamorig:"+b].head
    sh=(P("RightShoulder")-P("LeftShoulder")); sh.z=0
    tf=Vector((0,0,1)).cross(sh).normalized()
    kn=(P("LeftLeg")+P("RightLeg"))/2-(P("LeftUpLeg")+P("RightUpLeg"))/2; kn.z=0
    want=Vector((math.sin(math.radians(face)), -math.cos(math.radians(face)),0))
    print("FACING",round(x,2),round(y,2),"want",tuple(round(v,2) for v in want),"shoulder-fwd",tuple(round(v,2) for v in tf),"knee-dir",tuple(round(v,2) for v in kn.normalized()) if kn.length>1e-3 else None)
    # hair / glasses at head bone
    hb=arm.pose.bones["mixamorig:Head"]; hw=arm.matrix_world@hb.head; top=arm.matrix_world@arm.pose.bones["mixamorig:HeadTop_End"].head
    c=(hw+top)/2; r=(top-hw).length*0.62
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r,location=c+Vector((0,0,r*0.25))); h=bpy.context.object; h.scale=(1.05,1.05,0.75); h.data.materials.append(mat("h%06x"%hair,hexc(hair)))
    if hairstyle=="bob": bpy.ops.mesh.primitive_cylinder_add(radius=r*1.1,depth=r*1.4,location=c-Vector((0,0,r*0.2))); bpy.context.object.data.materials.append(mat("h%06x"%hair,hexc(hair)))
    fwd=Vector((math.sin(math.radians(face)), -math.cos(math.radians(face)),0))
    bpy.ops.mesh.primitive_cone_add(radius1=r*0.18,depth=r*0.45,location=c+fwd*r*0.95-Vector((0,0,r*0.35)),rotation=(math.pi/2,0,math.radians(face)+math.pi)); bpy.context.object.data.materials.append(mat("nose",(0.8,0.1,0.1)))  # red nose = facing marker
    if hairstyle=="ponytail": bpy.ops.mesh.primitive_cylinder_add(radius=r*0.3,depth=r*1.5,location=c-fwd*r*1.1-Vector((0,0,r*0.5))); bpy.context.object.data.materials.append(mat("h%06x"%hair,hexc(hair)))
    if hairstyle=="headband": bpy.ops.mesh.primitive_torus_add(major_radius=r*1.02,minor_radius=r*0.12,location=c+Vector((0,0,r*0.1))); bpy.context.object.data.materials.append(mat("hb",(1,1,1)))
    if False and glasses:
        for s in (-1,1):
            side=Vector((fwd.y,-fwd.x,0))*-1
            bpy.ops.mesh.primitive_torus_add(major_radius=r*0.28,minor_radius=r*0.05,location=c+fwd*r*0.95+side*s*r*0.35-Vector((0,0,r*0.1)),rotation=(math.pi/2,0,math.radians(face)))
            bpy.context.object.data.materials.append(mat("gl",(0.02,0.02,0.02)))
    for o in bpy.data.objects:
        if o not in pbefore: o["pid"]=pid
    return root
def camera(pos,look,lens=28):
    c=bpy.data.cameras.new("cam"); c.lens=lens; o=bpy.data.objects.new("cam",c); bpy.context.scene.collection.objects.link(o)
    o.location=pos; d=Vector(look)-Vector(pos); o.rotation_euler=d.to_track_quat("-Z","Y").to_euler(); bpy.context.scene.camera=o; return o
def sun(rot=(50,0,30),e=3):
    l=bpy.data.lights.new("sun","SUN"); l.energy=e; o=bpy.data.objects.new("sun",l); bpy.context.scene.collection.objects.link(o); o.rotation_euler=[math.radians(v) for v in rot]
def area(x,y,z,e=300,size=3):
    l=bpy.data.lights.new("a","AREA"); l.energy=e; l.size=size; o=bpy.data.objects.new("a",l); bpy.context.scene.collection.objects.link(o); o.location=(x,y,z)
def render(path,res=(1280,720),samples=48):
    s=bpy.context.scene; s.render.resolution_x,s.render.resolution_y=res; s.cycles.samples=samples; s.render.filepath=path; bpy.ops.render.render(write_still=True)

def collisions(margin=0.0):
    """print, per person, which non-person objects their body mesh intersects (BVH overlap)"""
    from mathutils.bvhtree import BVHTree
    dg=bpy.context.evaluated_depsgraph_get(); bpy.context.view_layer.update()
    def bvh(o):
        ev=o.evaluated_get(dg); me=ev.to_mesh(); mw=o.matrix_world
        vs=[mw@v.co for v in me.vertices]; ps=[tuple(p.vertices) for p in me.polygons]
        t=BVHTree.FromPolygons(vs,ps); ev.to_mesh_clear(); return (t,vs,ps)
    def top(o):
        while o.parent: o=o.parent
        return o.name
    vis=[o for o in bpy.data.objects if o.type=="MESH" and not o.hide_render]
    people={}; 
    for o in vis:
        if "pid" in o.keys(): people.setdefault(o["pid"],[]).append(o)
    others=[o for o in vis if "pid" not in o.keys() and o.dimensions.length<8]   # skip walls/floor
    ot=[(o,bvh(o)) for o in others]; bad=0; out=[]
    for pid,ms in people.items():
        body=[m for m in ms if m.parent and m.parent.type=="ARMATURE"]
        for m in body:
            bt,bv,bp=bvh(m)
            for o,(t,_,_) in ot:
                ov=bt.overlap(t)
                if ov and o.get("seat_of")==pid: print("CONTACT own seat",pid,len(ov)); continue
                if ov:
                    cs=[sum((bv[i] for i in bp[a]),Vector())/len(bp[a]) for a,b in ov]
                    bad+=1; print("COLLIDE person",pid,"x",top(o),len(ov),"at x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f"%(min(c.x for c in cs),max(c.x for c in cs),min(c.y for c in cs),max(c.y for c in cs),min(c.z for c in cs),max(c.z for c in cs)))
    print("COLLISIONS",bad); return bad

# ---------- people v2: Quaternius UAL mannequin (CC0) + its mocap clips ----------
UAL=A+"/ual/Universal Animation Library[Standard]/Unreal-Godot/UAL1_Standard.glb"
def _bake_clip(arm,clip,frame):
    act=bpy.data.actions.get(clip+"_Armature") or bpy.data.actions.get(clip)
    if arm.animation_data is None: arm.animation_data_create()
    arm.animation_data.action=act; bpy.context.scene.frame_set(int(frame)); bpy.context.view_layer.update()
    keep={pb.name:pb.matrix_basis.copy() for pb in arm.pose.bones}
    arm.animation_data.action=None
    for pb in arm.pose.bones: pb.matrix_basis=keep[pb.name]
    bpy.context.view_layer.update()
def _B(arm,b): return arm.matrix_world@arm.pose.bones[b].head
def _fwd(arm):
    sh=_B(arm,"upperarm_r")-_B(arm,"upperarm_l"); sh.z=0
    return Vector((0,0,1)).cross(sh).normalized()
def person2(x,y,face=0,clip="Idle_Loop",frame=1,body=0x24324f,hair=0x222222,hairstyle="short",height=1.72,seat=None,seat_obj=None,extra=None,**_):
    """face: yaw deg, 0 = looks toward -Y. clip: UAL animation name. seat: seat-top height (m) for sitting clips.
    extra: list of (bone, axis 'X'|'Y'|'Z', deg) local rotations added after the clip (e.g. raise a glass)."""
    global _PID; _PID+=1; pid=_PID; pbefore=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=UAL); new=[o for o in bpy.data.objects if o not in pbefore]
    for o in [o for o in new if o.type=="MESH" and o.parent is None]: bpy.data.objects.remove(o)
    new=[o for o in bpy.data.objects if o not in pbefore]
    arm=[o for o in new if o.type=="ARMATURE"][0]; root=arm
    while root.parent: root=root.parent
    for o in new:
        if o.type=="MESH": o.data.materials.clear(); o.data.materials.append(mat("p%06x"%body,hexc(body)))
    _bake_clip(arm,clip,frame)
    for b,ax,deg in (extra or []):
        pb=arm.pose.bones[b]; pb.rotation_mode="XYZ"; r=list(pb.rotation_euler); r["XYZ".index(ax)]+=math.radians(deg); pb.rotation_euler=r
    bpy.context.view_layer.update()
    # scale to height (standing reference = 1.72 m mannequin assumed ~1.8)
    root.rotation_mode="XYZ"; root.scale=tuple(v*height/1.8 for v in root.scale); bpy.context.view_layer.update()
    want=Vector((math.sin(math.radians(face)),-math.cos(math.radians(face)),0))
    got=_fwd(arm); ang=math.atan2(want.y,want.x)-math.atan2(got.y,got.x)
    root.rotation_euler.z+=ang; bpy.context.view_layer.update()
    pts=_ev_pts([o for o in new if o.type=="MESH"])
    if seat is not None:
        hb=_B(arm,"pelvis"); th=(_B(arm,"thigh_l")+_B(arm,"calf_l"))/2
        tz=min(p.z for p in pts if (Vector((p.x,p.y))-Vector((th.x,th.y))).length<0.08)
        root.location=(root.location.x+x-hb.x,root.location.y+y-hb.y,root.location.z+seat-tz)
    else:
        zmin=min(p.z for p in pts); hb=_B(arm,"pelvis")
        root.location=(root.location.x+x-hb.x,root.location.y+y-hb.y,root.location.z-zmin)
    bpy.context.view_layer.update()
    got=_fwd(arm); print("FACING2",pid,round(x,2),round(y,2),"want",tuple(round(v,2) for v in want),"got",tuple(round(v,2) for v in got))
    # hair cap + red nose marker
    h=_B(arm,"Head"); n=_B(arm,"neck_01"); up=(h-n).normalized(); r=0.11*height/1.72; c=h+up*r*0.9; fwd=_fwd(arm)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r,location=c-fwd*r*0.15+up*r*0.15); o=bpy.context.object; o.scale=(1.0,1.0,0.8); o.data.materials.append(mat("h%06x"%hair,hexc(hair)))
    if hairstyle=="bob": bpy.ops.mesh.primitive_cylinder_add(radius=r*1.05,depth=r*1.3,location=c-fwd*r*0.25-up*r*0.4); bpy.context.object.data.materials.append(mat("h%06x"%hair,hexc(hair)))
    if hairstyle=="ponytail": bpy.ops.mesh.primitive_cylinder_add(radius=r*0.3,depth=r*1.5,location=c-fwd*r*1.1-up*r*0.6); bpy.context.object.data.materials.append(mat("h%06x"%hair,hexc(hair)))
    if hairstyle=="headband": bpy.ops.mesh.primitive_torus_add(major_radius=r*1.02,minor_radius=r*0.12,location=c); bpy.context.object.data.materials.append(mat("hb",(1,1,1)))
    bpy.ops.mesh.primitive_cone_add(radius1=r*0.16,depth=r*0.4,location=c+fwd*r*0.95-up*r*0.55,rotation=(math.pi/2,0,math.atan2(fwd.y,fwd.x)-math.pi/2)); bpy.context.object.data.materials.append(mat("nose",(0.8,0.1,0.1)))
    for o in bpy.data.objects:
        if o not in pbefore: o["pid"]=pid
    if seat_obj is not None:
        for o in [seat_obj,*seat_obj.children_recursive]: o["seat_of"]=pid
    PEOPLE.append((root,clip,frame,extra or []))
    return root

def _hits(pid,with_seat=False):
    from mathutils.bvhtree import BVHTree
    dg=bpy.context.evaluated_depsgraph_get(); bpy.context.view_layer.update()
    def bvh(o):
        ev=o.evaluated_get(dg); me=ev.to_mesh(); mw=o.matrix_world
        t=BVHTree.FromPolygons([mw@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons]); ev.to_mesh_clear(); return t
    vis=[o for o in bpy.data.objects if o.type=="MESH" and not o.hide_render]
    body=[o for o in vis if o.get("pid")==pid and o.parent and o.parent.type=="ARMATURE"]
    others=[o for o in vis if "pid" not in o.keys() and o.dimensions.length<8 and (with_seat or o.get("seat_of")!=pid)]
    bts=[bvh(b) for b in body]; out=[]
    for o in others:
        t=bvh(o); n=sum(len(bt.overlap(t)) for bt in bts)
        if n: out.append((o,n))
    return out
def settle(root,seat_obj=None,step=0.02,maxsteps=20):
    """move a person (and their seat) the shortest way (back, forward, left, right) until the body touches nothing
    except its own seat; then lift off the seat by up to 4 cm if it sinks in"""
    pid=root.get("pid"); arm=root if root.type=="ARMATURE" else [o for o in root.children_recursive if o.type=="ARMATURE"][0]
    f=_fwd(arm); dirs=[-f,f,Vector((f.y,-f.x,0)),Vector((-f.y,f.x,0))]
    movers=[root]+([seat_obj] if seat_obj else [])
    start=None; i=0
    for j in range(4):
        if not [h for h in _hits(pid,with_seat=True) if h[0].get("seat_of")==pid and h[1]>40]: break
        root.location.z+=0.01; bpy.context.view_layer.update()
    start=[o.location.copy() for o in movers]
    if _hits(pid):
        for d in dirs:
            ok=False
            for i in range(1,maxsteps+1):
                for o,s0 in zip(movers,start): o.location=s0+d*step*i
                bpy.context.view_layer.update()
                hh=_hits(pid)
                if not hh: ok=True; break
                if i in (1,10,20): print("  try",pid,tuple(round(v,2) for v in d),i,[(o.name,n) for o,n in hh][:3])
            if ok: break
        else:
            for o,s0 in zip(movers,start): o.location=s0
            bpy.context.view_layer.update()
    left=_hits(pid)
    def top(o):
        while o.parent: o=o.parent
        return o.name
    print("SETTLE",pid,"moved %.2fm"%((root.location-start[0]).length),"remaining",[(top(o),n) for o,n in left])
    return left

def hold_mug(root,side="r",c=0xf2b632):
    arm=root if root.type=="ARMATURE" else [o for o in root.children_recursive if o.type=="ARMATURE"][0]; h=_B(arm,"hand_"+side); m=arm.matrix_world@arm.pose.bones["middle_01_"+side].head
    p=(h+m)/2; o=cylo(0.045,0.13,p.x,p.y,p.z-0.06,c); o["pid"]=root.get("pid"); o["mug"]=1; f=cylo(0.046,0.03,p.x,p.y,p.z+0.07,0xffffff); f["pid"]=root.get("pid"); f["mug"]=1


# ---------- animation helpers ----------
def _attach(o,arm,bone):
    mw=o.matrix_world.copy(); o.parent=arm; o.parent_type="BONE"; o.parent_bone=bone
    bpy.context.view_layer.update(); o.matrix_world=mw; bpy.context.view_layer.update()
def animate(root,clip,frame=1,length=130,extra_keys=None,ik=None):
    """play a UAL clip (looped) on this person so that scene frame 1 shows clip frame `frame` (the pose used for placement).
    extra_keys: list of (bone, axis, [(scene_frame, deg), ...]) layered on top with COMBINE blending."""
    arm=root if root.type=="ARMATURE" else [o for o in root.children_recursive if o.type=="ARMATURE"][0]
    pid=root.get("pid")
    # glue accessories (hair, nose, mugs) to head / hands so they follow the motion
    for o in [o for o in bpy.data.objects if o.get("pid")==pid and o.type=="MESH" and o.parent is None]:
        p=o.matrix_world.translation
        best=min(("Head","hand_l","hand_r"),key=lambda b:(p-_B(arm,b)).length)
        _attach(o,arm,best)
        if o.get("mug"):  # a drink stays upright whatever the wrist does
            up=bpy.data.objects.get("world_up") or bpy.data.objects.new("world_up",None)
            if up.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(up)
            c=o.constraints.new("COPY_ROTATION"); c.target=up
    act=bpy.data.actions.get(clip+"_Armature") or bpy.data.actions.get(clip)
    if arm.animation_data is None: arm.animation_data_create()
    ad=arm.animation_data; L=act.frame_range[1]-act.frame_range[0]
    def deg_at(keys,f):
        for (f0,d0),(f1,d1) in zip(keys,keys[1:]):
            if f0<=f<=f1: t=(f-f0)/max(1,f1-f0); t=0.5-0.5*math.cos(math.pi*t); return d0+(d1-d0)*t
        return keys[-1][1]
    # bake clip (looped) + extra euler offsets into one action, frame by frame (same maths as the still pose)
    frames={}
    for f in range(1,length+1):
        ad.action=act; bpy.context.scene.frame_set(int(act.frame_range[0]+((frame-1+f-1)%L)))
        frames[f]={pb.name:pb.matrix_basis.copy() for pb in arm.pose.bones}
    ad.action=None
    out=bpy.data.actions.new("baked_%d"%pid); fc={}
    for f,pose in frames.items():
        for pb in arm.pose.bones: pb.matrix_basis=pose[pb.name]
        for bone,ax,keys in (extra_keys or []):
            pb=arm.pose.bones[bone]; e=pb.matrix_basis.to_euler("XYZ"); i="XYZ".index(ax); e[i]+=math.radians(deg_at(keys,f))
            loc=pb.matrix_basis.to_translation(); pb.matrix_basis=Matrix.Translation(loc)@e.to_matrix().to_4x4()
        for pb in arm.pose.bones:
            m=pb.matrix_basis; q=m.to_quaternion(); t=m.to_translation()
            for path,vals in (("rotation_quaternion",q),("location",t)):
                dp='pose.bones["%s"].%s'%(pb.name,path)
                for i,v in enumerate(vals):
                    k=(dp,i)
                    if k not in fc: fc[k]=out.fcurves.new(dp,index=i,action_group=pb.name)
                    fc[k].keyframe_points.insert(f,v,options={"FAST"})
    for pb in arm.pose.bones: pb.rotation_mode="QUATERNION"
    ad.action=out
    # hand IK: ik = {"hand_r": [(frame, (x,y,z)), ...], ...}; targets are animated empties, checked by check_hands()
    for hand,keys in [(h,k) for h,k in (ik or {}).items() if h.startswith("aim_")]:
        b=hand[4:]; e=bpy.data.objects.new("aim_%d_%s"%(pid,b),None); bpy.context.scene.collection.objects.link(e)
        for f,p in keys: e.location=p; e.keyframe_insert("location",frame=f)
        c=arm.pose.bones[b].constraints.new("DAMPED_TRACK"); c.target=e; c.track_axis="TRACK_Y"; AIMS.append((arm,e))
        ax=os.environ.get("PALM_AXIS","NONE")  # measured: UAL hands already palm-down; -Z/Z flips them (PALMUP 90)
        if (ik or {}).get("palm_down") and ax!="NONE":   # roll the hand so the palm faces the keyboard
            dn=bpy.data.objects.get("palm_floor") or bpy.data.objects.new("palm_floor",None)
            if dn.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(dn)
            dn.location=(0,0,-50)
            c2=arm.pose.bones[b].constraints.new("LOCKED_TRACK"); c2.target=dn; c2.lock_axis="LOCK_Y"; c2.track_axis=ax
    for hand,keys in [(h,k) for h,k in (ik or {}).items() if not h.startswith("aim_") and h!="palm_down"]:
        side=hand[-1]; e=bpy.data.objects.new("ik_%d_%s"%(pid,side),None); bpy.context.scene.collection.objects.link(e); e["ik_of"]=pid
        for f,p in keys:
            e.location=p; e.keyframe_insert("location",frame=f)
        for fcu in e.animation_data.action.fcurves:
            for k in fcu.keyframe_points: k.interpolation="BEZIER"
        c=arm.pose.bones["lowerarm_"+side].constraints.new("IK"); c.target=e; c.chain_count=2; c.use_tail=True
        # elbow hint: pole below and outside the shoulder
        sh=_B(arm,"upperarm_"+side); f0=_fwd(arm); out_=Vector((f0.y,-f0.x,0)) if side=="r" else Vector((-f0.y,f0.x,0))
        pl=bpy.data.objects.new("pole_%d_%s"%(pid,side),None); bpy.context.scene.collection.objects.link(pl)
        pl.location=sh+out_*0.6-Vector((0,0,0.6))-f0*0.2; pl.parent=None
        c.pole_target=pl; c.pole_angle=math.radians(-90)
        IKS.append((arm,"hand_"+side,e))
    bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
def check_frames(first=1,last=120,every=6):
    tot=0
    for f in range(first,last+1,every):
        bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
        import io,contextlib
        print("FRAME",f); n=collisions()
    bpy.context.scene.frame_set(first)

def check_hands(first=1,last=120,every=2,tol=0.03):
    """hand bone must reach its IK target every checked frame"""
    bad=0; worst=0
    for f in range(first,last+1,every):
        bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
        for arm,b,e in IKS:
            pb=arm.pose.bones[b]; d=((arm.matrix_world@pb.head)-e.matrix_world.translation).length
            worst=max(worst,d)
            if d>tol: bad+=1; print("HAND miss frame",f,arm.name,b,"%.3f m"%d)
    print("HANDS bad",bad,"worst %.3f m"%worst); bpy.context.scene.frame_set(first); return bad

def lift_until_clear(arm,frames=range(1,121,8),step=0.005,maxlift=0.08):
    """raise this person's IK targets (delta_location) until the body touches nothing at the sampled frames"""
    pid=arm.get("pid"); es=[e for a,b,e in IKS if a==arm]+[e for a,e in AIMS if a==arm]
    lift=0.0
    while lift<=maxlift:
        bad=0
        for f in frames:
            bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
            hh=_hits(pid)
            if hh:
                bad+=1
                if lift>=maxlift-1e-6: print("  still",f,[(o.name,n) for o,n in hh])
                break
        if not bad: break
        lift+=step
        for e in es: e.delta_location.z=lift
    print("LIFT",pid,"%.3f m"%lift, "ok" if lift<=maxlift else "FAILED")
    bpy.context.scene.frame_set(1)


def palm_down(arm,side):
    """z of the palm normal (-1 = palm faces straight down)"""
    a=_B(arm,"index_01_"+side)-_B(arm,"pinky_01_"+side); b=_B(arm,"middle_01_"+side)-_B(arm,"hand_"+side)
    n=a.cross(b).normalized(); return n.z if side=="r" else -n.z
