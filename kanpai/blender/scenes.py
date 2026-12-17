import sys, math; import os; BL=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,BL); from lib import *; from lib import _B, _fwd
TYPING=[]; TOAST=[]
R=math.radians; PH=A+"/ph/"
NAVY=0x24324f; WHITE=0xf4f4f4; BEIGE=0xd8c3a5; VEST=0x7a7a7a; MUST=0xd6a336
MAN=dict(body=NAVY,glasses=True,hair=0x2a2a2a); YOUNG=dict(body=WHITE,hair=0x6b4a2a); BOB=dict(body=BEIGE,hairstyle="bob",hair=0x1e1e1e,height=1.6)
SEN=dict(body=VEST,hair=0xcfcfcf,glasses=True); PONY=dict(body=MUST,hairstyle="ponytail",hair=0x4a3020,height=1.6)
def windows(x,y0,y1,sill=0.9,top=2.4,glass=0xbfe3ff,frame=0x7a6a5a,panes=5,emit=1.5,axis="y"):
    L=y1-y0
    boxo(0.12,L,sill,x,(y0+y1)/2,0,0xe8e2d4) if axis=="y" else boxo(L,0.12,sill,(y0+y1)/2,x,0,0xe8e2d4)
    boxo(0.12,L,2.8-top,x,(y0+y1)/2,top,0xe8e2d4) if axis=="y" else boxo(L,0.12,2.8-top,(y0+y1)/2,x,top,0xe8e2d4)
    g=boxo(0.02,L,top-sill,x+0.03,(y0+y1)/2,sill,glass) if axis=="y" else boxo(L,0.02,top-sill,(y0+y1)/2,x-0.03,sill,glass)
    g.data.materials.clear(); g.data.materials.append(mat("glass%06x"%glass,hexc(glass),emit))
    for i in range(panes+1):
        p=y0+i*L/panes
        boxo(0.1,0.06,top-sill,x,p,sill,frame) if axis=="y" else boxo(0.06,0.1,top-sill,p,x,sill,frame)
    for zz in (sill,top-0.06): boxo(0.1,L,0.06,x,(y0+y1)/2,zz,frame) if axis=="y" else boxo(L,0.1,0.06,(y0+y1)/2,x,zz,frame)
def chair(x,y,z,rot,fit=1.0):
    return kenney("chairDesk",x,y,z,rot+math.pi,fit=fit,color=0x3a4a66)
def long_table(x,y,w,d,c=0xa86b3c,h=0.72):
    boxo(w,d,0.05,x,y,h-0.05,c)
    for a in (-1,1):
        for b in (-1,1): boxo(0.07,0.07,h-0.05,x+a*(w/2-0.08),y+b*(d/2-0.08),0,c)
def office(shot):
    reset()
    boxo(10,8,0.02,0,0,-0.02,0x6f8191)                       # blue-grey carpet
    boxo(10,0.1,2.8,0,4.05,0,0xe8e2d4); boxo(0.1,8,2.8,-5.05,0,0,0xe8e2d4); boxo(10,0.1,2.8,0,-4.05,0,0xe8e2d4)
    boxo(10,8,0.05,0,0,2.8,0xf2f2ee)
    for x in (-3,0,3):
        for y in (-2.5,0,2.5): o=cylo(0.01,0.02,x,y,2.77,0xffffff,0); bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,2.77)); c=bpy.context.object; c.scale=(1.2,0.25,0.02); c.data.materials.append(mat("ceil",(1,1,1),1.5))
    windows(5.05,-4,4)
    for i in range(8): boxo(2,2,3+(i*37%5)*1.5,8.5+(i%3),-7+i*2,-2,[0xe8d8c8,0xd8c8b8,0xc8d0d8][i%3])
    # back wall: door (left), whiteboard, cabinet, water cooler
    boxo(0.95,0.06,2.1,-4,3.98,0,0x8a5a3a); boxo(0.4,0.02,0.5,-4,3.94,1.2,0xd0e0e8)
    boxo(1.8,0.04,1.1,-1.6,3.8,0.9,0xfafafa); boxo(1.86,0.08,0.04,-1.6,3.78,0.86,0x999999)
    for a in (-0.88,0.88): boxo(0.04,0.04,2.0,-1.6+a,3.85,0,0x999999); boxo(0.04,0.5,0.04,-1.6+a,3.85,0.03,0x999999)
    if shot=="20a":
        import random; random.seed(3)
        for i in range(110): boxo(0.12,0.02,0.12,-2.4+random.random()*1.6,3.75,1.05+random.random()*0.85,0xe0403a)
    kenney("bookcaseClosedDoors",0.8,3.7,0,R(180),fit=1.9,color=0xc8ccca)
    boxo(0.32,0.32,1.0,2.6,3.7,0,0xf0f0f0); cylo(0.13,0.4,2.6,3.7,1.0,0x8fc8f0)
    # coworker desks along left wall
    for y in (2.6,1.1,-0.4,-1.9):
        imp(PH+"metal_office_desk/metal_office_desk_1k.gltf",-4.55,y,0,R(-90),fit=1.3,axis="x")
        kenney("computerScreen",-4.75,y,0.75,R(90),fit=0.42); chair(-3.75,y,0,R(90),fit=1.0)
    # long table + chairs
    long_table(-0.5,-0.3,1.1,3.6)
    chairs=[]
    for y in (0.8,-0.3,-1.4):
        chairs.append(chair(-1.4,y,0,R(-90),fit=1.0)); chairs.append(chair(0.4,y,0,R(90),fit=1.0))
    # man's desk by the window
    imp(PH+"metal_office_desk/metal_office_desk_1k.gltf",3.9,0,0,R(90),fit=1.3,axis="x"); imp(PH+"metal_office_desk/metal_office_desk_1k.gltf",3.9,-1.35,0,R(90),fit=1.3,axis="x")
    kenney("computerScreen",4.15,0.1,0.75,R(-90),fit=0.42); chair(3.05,-0.1,0,R(-90),fit=1.0)
    kenney("lampRoundTable",4.2,0.45,0.75,0,fit=0.4,color=0xfff1c8)
    boxo(0.4,0.9,1.0,4.75,-3.2,0,0x8a5a3a); imp(PH+"vintage_electric_kettle/vintage_electric_kettle_1k.gltf",4.75,-3.0,1.0,0,fit=0.25)
    if shot=="17":
        for a in [person2(-2.0,3.2,180+20,"Idle_Talking_Loop",20,**YOUNG),person2(-1.0,3.0,180-25,"Idle_Loop",1,**PONY),person2(0.1,2.4,180-55,"Interact",20,**MAN)]: settle(a)
        cam=((-0.5,-3.8,1.6),(-0.9,3.5,1.1),26)
    if shot=="19":
        for c in chairs: c.hide_render=True
        for c in [c for c in bpy.data.objects if any(p in chairs for p in c.children_recursive) or c in chairs or any(c in p.children_recursive for p in chairs)]: c.hide_render=True
        TYPING.clear()
        for y,who,xx,f,act in ((0.8,BOB,-1.6,90,"talk"),(-0.3,YOUNG,-1.42,90,"type"),(0.8,SEN,0.32,-90,"type"),(-0.3,PONY,0.56,-90,"talk"),(-1.4,MAN,0.32,-90,"type")):
            ch=chair(xx,y,0,R(-90 if xx<0 else 90),fit=0.88)
            p=person2(xx,y,f,"Sitting_Talking_Loop" if act=="talk" else "Sitting_Idle_Loop",30 if act=="talk" else 1,seat=0.47,seat_obj=ch,**who); settle(p,ch)
            lx=(-0.92 if xx<0 else -0.11) if act=="type" else (-0.7 if xx<0 else -0.3)
            kenney("laptop",lx,y,0.72,R(-90 if xx<0 else 90),fit=0.32,axis="x")
            if act=="type": TYPING.append((p,Vector((lx,y,0.72)),Vector((1 if xx<0 else -1,0,0))))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.25,location=(-0.5,1.3,1.75)); l=bpy.context.object; l.data.materials.append(mat("lantern",(0.96,0.94,0.9),0.4))
        cam=((-0.5,-3.85,2.6),(-0.5,0.6,0.7),26)
    if shot=="20a":
        for a in [person2(-2.2,2.7,180-10,"Idle_Talking_Loop",10,**YOUNG),person2(-1.5,2.4,180,"Idle_Loop",1,**MAN),person2(-0.7,2.7,180+10,"Idle_Talking_Loop",40,**PONY)]: settle(a)
        cam=((-1.2,-2.4,1.55),(-1.5,4,1.3),26)
    sun((55,0,-60),2.0); area(0,0,2.6,150,6)
    camera(*cam)
def izakaya(shot):
    reset(); s=bpy.context.scene; s.world.node_tree.nodes["Background"].inputs[0].default_value=(0.05,0.06,0.1,1)
    boxo(8,7,0.02,0,0,-0.02,0x7a5a3a); boxo(8,0.1,2.6,0,3.5,0,0xd8c49a); boxo(0.1,7,2.6,-4,0,0,0xd8c49a); boxo(0.1,7,2.6,4,0,0,0xd8c49a)
    boxo(8,7,0.06,0,0,2.6,0x5a3a20)
    for x in (-3,-1.5,0,1.5,3): boxo(0.15,7,0.12,x,0,2.48,0x4a2a18)
    windows(3.44,0.4,3.0,sill=0.8,top=2.2,glass=0x1c2c4c,frame=0x5a3a20,panes=4,emit=0.3,axis="x")
    # counter + kitchen
    boxo(2.8,0.6,1.0,-2.65,2.0,0,0x7a4a2a); boxo(2.9,0.7,0.05,-2.65,2.0,1.0,0x9a6a3a)
    kenney("kitchenStove",-3.2,3.2,0,R(180),dims=(0.8,0.5,0.9)); kenney("kitchenCabinet",-2.2,3.2,0,R(180),dims=(0.8,0.5,0.9))
    for i,x in enumerate((-3.6,-3.2,-2.8,-2.4,-2.0,-1.6)): boxo(0.32,0.01,0.6,x,3.43,1.7,0xf4ecd8)  # menu tags
    for x in (-3.5,-2.6,-1.7): imp(PH+"wooden_stool_01/wooden_stool_01_1k.gltf",x,1.4,0,0,fit=0.6)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.22,depth=0.5,location=(-0.5,2.4,2.0)); l=bpy.context.object; l.data.materials.append(mat("redlan",(1,0.27,0.13),3))
    area(-0.5,2.4,1.6,15,0.4)
    imp(PH+"wooden_table_02/wooden_table_02_1k.gltf",0,0.6,0,0,dims=(2.4,1.1,0.72))
    TOAST.clear(); st={}
    for x in (-0.8,0,0.85): st[(x,1.6)]=imp(PH+"wooden_stool_01/wooden_stool_01_1k.gltf",x,1.6,0,0,fit=0.45)
    for x in (-0.7,0.7): st[(x,-0.3)]=imp(PH+"wooden_stool_01/wooden_stool_01_1k.gltf",x,-0.3,0,0,fit=0.45)
    TR=[("upperarm_r","Y",60)]; TL=[("upperarm_l","Y",-60)]
    for (x,y),f,who,ex in (((0,1.6),0,MAN,TR),((-0.8,1.6),-12,YOUNG,TL),((0.85,1.6),12,SEN,TR),((-0.7,-0.3),180-25,BOB,TR),((0.7,-0.3),180+25,PONY,TL)):
        p=person2(x,y,f,"Sitting_Idle_Loop",1,seat=0.45,seat_obj=st[(x,y)],**who); settle(p,st[(x,y)]); hold_mug(p,"r" if ex is TR else "l"); TOAST.append((p,"r" if ex is TR else "l"))
    settle(person2(-2.55,2.55,-15,"Idle_Loop",1,body=0x2b3a66,hairstyle="headband",hair=0x555555))
    for x,y in ((-0.4,0.6),(0.4,0.6),(0,0.45)): cylo(0.12,0.03,x,y,0.73,0xeeeeee)
    for x,y in ((-0.3,0.85),(0.35,0.35)): cylo(0.05,0.15,x,y,0.73,0xf2b632); cylo(0.051,0.03,x,y,0.88,0xffffff)
    sun((60,0,20),0.3); area(0,0.5,2.5,180,3); area(0,-2.5,2.2,80,3)
    camera((0,-2.7,2.2),(0,1.4,1.0),26)
if __name__=="__main__":
    import sys; which=sys.argv[sys.argv.index("--")+1]; samples=int(sys.argv[sys.argv.index("--")+2]); res=sys.argv[sys.argv.index("--")+3]
    w,h=map(int,res.split("x"))
    (office if which!="11" else izakaya)(which)
    vid=len(sys.argv)>sys.argv.index("--")+4 and sys.argv[sys.argv.index("--")+4]=="vid"
    if not vid:
        collisions()
        if samples>1: render(f"{BL}/out/bl_{which}.png",(w,h),samples)
    else:
        sc=bpy.context.scene; sc.frame_start=1; sc.frame_end=120; sc.render.fps=24
        def armof(r): return r if r.type=="ARMATURE" else [o for o in r.children_recursive if o.type=="ARMATURE"][0]
        tp={id(p):(lp,d) for p,lp,d in TYPING}; to={id(p):s for p,s in TOAST}
        for root,clip,frame,extra in PEOPLE:
            ik=None; a=armof(root)
            if id(root) in tp:   # typing: both wrists on the keyboard, small alternating taps
                lp,d=tp[id(root)]; side=Vector((d.y,-d.x,0)); kb=lp-d*0.14+Vector((0,0,0.085))
                ik={}
                for s,sg in (("r",1),("l",-1)):  # side = the person's right
                    base=kb+side*sg*0.055; keys=[]
                    for f in range(1,121,4):
                        ph=((f//4)+(0 if s=="r" else 1))%2
                        keys.append((f,base+Vector((0,0,0.025*ph))+side*0.01*math.sin(f*0.7)))
                    ik["hand_"+s]=keys
                    ik["aim_hand_"+s]=[(f,p+d*0.1-Vector((0,0,0.03))) for f,p in keys]
                ik["palm_down"]=True
            if id(root) in to:   # kanpai: glass hand rises toward the table centre twice
                s=to[id(root)]; sh=_B(a,"upperarm_"+s); f0=_fwd(a)
                ctr=Vector((0,0.6,1.15)); dirc=(ctr-sh); dirc.z=0; dirc.normalize()
                rest=sh+f0*0.3; rest.z=0.86; up=sh+dirc*0.5+Vector((0,0,0.06))
                hk=[(1,rest),(16,up),(26,up+Vector((0,0,0.03))),(38,rest),(64,rest),(78,up),(88,up+Vector((0,0,0.03))),(100,rest),(120,rest)]
                ik={"hand_"+s:hk,"aim_hand_"+s:[(f,p+((ctr-p)*Vector((1,1,0))).normalized()*0.2+Vector((0,0,0.02))) for f,p in hk]}
            animate(root,clip,frame,130,None,ik)
            if id(root) in tp: lift_until_clear(armof(root))
        cam=sc.camera; p0=cam.location.copy(); fwd=cam.matrix_world.to_quaternion()@Vector((0,0,-1))
        cam.keyframe_insert("location",frame=1); cam.location=p0+fwd*0.6; cam.keyframe_insert("location",frame=120)
        for fc in cam.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation="SINE"
        check_frames(1,120,6); check_hands(1,120,2)
        # left hand must stay on the person's left (crossed wrists = bug)
        crossed=0
        for f in range(1,121,4):
            sc.frame_set(f); bpy.context.view_layer.update()
            for root,clip,frame,extra in PEOPLE:
                a=armof(root); rt=_B(a,"upperarm_r")-_B(a,"upperarm_l"); rt.z=0; rt.normalize()
                if (_B(a,"hand_r")-_B(a,"hand_l")).dot(rt)<0.02:
                    crossed+=1; print("CROSSED",root.get("pid"),"frame",f)
        print("CROSSED total",crossed)
        tids={id(p) for p,_,_ in TYPING}; palmup=0
        for f in range(1,121,8):
            sc.frame_set(f); bpy.context.view_layer.update()
            for root,clip,frame,extra in PEOPLE:
                if id(root) not in tids: continue
                for s_ in "rl":
                    z=palm_down(armof(root),s_)
                    if z>-0.5: palmup+=1; print("PALMUP",root.get("pid"),s_,"frame",f,round(z,2))
        print("PALMUP total",palmup)
        if os.environ.get("CLOSE"):
            cx,cy=map(float,os.environ["CLOSE"].split(","))
            cam.animation_data_clear(); cam.location=(cx-1.0,cy-1.2,1.45); d=Vector((cx,cy,0.8))-cam.location; cam.rotation_euler=d.to_track_quat("-Z","Y").to_euler(); cam.data.lens=35
        if os.environ.get("WBF"):
            sc.frame_set(int(os.environ["WBF"])); sc.render.engine="CYCLES"; sc.cycles.device="CPU"; sc.cycles.samples=4; sc.render.resolution_x,sc.render.resolution_y=640,360
            sc.render.filepath=os.environ["WBOUT"]; bpy.ops.render.render(write_still=True); WB=1
        if samples>1:
            first=int(sys.argv[sys.argv.index("--")+5]) if len(sys.argv)>sys.argv.index("--")+5 else 1
            last=int(sys.argv[sys.argv.index("--")+6]) if len(sys.argv)>sys.argv.index("--")+6 else 120
            s2=bpy.context.scene; s2.render.resolution_x,s2.render.resolution_y=w,h; s2.cycles.samples=samples
            VD=os.environ.get("VIDDIR",f"{BL}/out/vid_{which}"); os.makedirs(VD,exist_ok=True)
            s2.render.filepath=VD+"/f_####"; s2.frame_start=first; s2.frame_end=last
            bpy.ops.render.render(animation=True)
