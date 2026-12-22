"""The same cedar bar as seen by a glass on the counter. Local zero is the oak surface."""
from types import SimpleNamespace
from stage import *
from glassware import Stein,crystal
from joints import mul,point,rigid,T,frame,around,aim
from handpose import Hand
from bones import side
from players import Performance, Troupe, sweep, track, pulse, deg


def sake_row(p,rng,colors,brass,labels,dark,start,end,z,y,pack=1.,skip=None):
    x=start
    i=0
    while x<end:
        r=rng.uniform(.033,.049)*pack
        h=rng.uniform(.267,.391)*pack
        x+=r+.008
        if skip is None or not skip(x):
            p.local((x,y+rng.uniform(-.022,.023),z),zr(rng.normal(0,.314)))
            hue=col(rng.choice(['22342d','12262a','344035','502617','704213','351616','263246']))
            p.lathe(colors,[(h*t,r*k) for t,k in [(0,.927),(.008,.983),(.019,1),(.56,1),(.603,.971),(.65,.89),(.736,.51),(.794,.357),(.957,.357),(.976,.41),(1.,.394)]],n=22,color=hue)
            hue=col(rng.choice(['f1dab1','f8c775','f7e4c4','a84225','ffe1a2','f5eece','e2cca2','264258']))
            p.lathe(labels,[(.081*h,r*1.014),(.49*h,r*1.014)],n=24,cap=False,color=hue)
            p.lathe(brass if i%4==2 else dark,[(.911*h,r*.387),(.949*h,r*.456),(h,r*.452),(1.011*h,r*.411)],n=18)
            if abs(x)<1.387 and z<1.002:
                caption=('山嵐','七福','月見','光','雪解','竹鶴山','響海','旅人','白波雲','福禄','華')[i%11]
                pos=p.offset+p.rot@[0.,-r*1.049,.287*h]
                a=np.arctan2(p.rot[1,0],p.rot[0,0])
                label(caption,dark if np.mean(hue)>.16 else brass,pos,h*.199,a,spacing=.52,vertical=True,serif=bool(i%2))
            else:
                for j in range(4):
                    p.box(dark,(0,-r*1.028,(.143+j*.086)*h),(.421*r,.0012,h*(.031+.017*sin(i+j))))
            p.box(brass,(.512*r,-.886*r,.211*h),(.161*r,.002,h*.209),zr(.519))
        x+=r+.009
        i+=1


def lamps(anchor,shade,ink,r=.146,style=0,parent=None):
    p=Parts().local(anchor)
    q=np.linspace(-1.42,1.42,77)
    profile=np.cos(q)**.591*(1+.018*np.cos(84*np.sin(q)))
    p.lathe(shade,list(zip(r*1.393*np.sin(q),r*profile)),n=44)
    for sign in [-1,1]:
        p.lathe(ink,[(sign*r*1.299,r*.483),(sign*r*1.464,r*.47),(sign*r*1.489,r*.39)])
    p.rod(ink,[0,0,1.48*r],[0,0,1.87],.0031)
    p.bake('Chōchin',parent)


def bar(s,clock=False,till=False,back=.498):
    oak=wood('Burnished counter','411710','a65023',(.642,69,5.8),.214)
    slat=wood('Shōji grid','4f1a11','b15d28',(16.7,21.1,2.8),.322)
    beam=wood('Charred joist','210e0e','60251a',(.817,70.,6.21),.362)
    join=mat('Dark joints','270f0c',.282,metal=.227)
    pigment=surface('Clay plaster','b57a4a',.69,scale=73)
    amber=lit('Hidden gold','ff971f',5.859)
    shade=lit('Dyed paper','ff5326',3.64)
    ink=mat('Lettering','2b1612',.52)
    brass=surface('Brass ferrule','c78b43',.255,.81,scale=59)
    dark=mat('Seals','221816',.317,metal=.144)
    ceramic=mat('Glazed stoneware','ffffff',.174,.467,paint=True,coat=.46)
    labels=mat('Tradition','ffffff',.584,.181,paint=True)
    p=Parts()
    p.box(oak,(0,.5*(back-.46),-.046),(4.76,back+.46,.092))
    p.box(slat,(0,-.453,-.387),(4.68,.054,.64))
    p.box(beam,(0,-.435,-.089),(4.72,.089,.039))
    p.box(brass,(0,-.461,-.061),(4.72,.002,.006))
    for j in range(-16,17):
        p.box(slat,(j*.134,-.501,-.479),(.039,.029,.723))
    p.box(oak,(0,1.492,-.571),(7,.072,.991))
    p.box(pigment,(0,1.497,.958),(7,.081,2.149))
    for i in range(-3,4):
        x=(i+.5)*1.18
        p.box(slat,(x,1.369,.681),(.091,.235,2.14))
        p.box(brass,(x,1.245,.314),(.098,.032,.019))
        for v in (-.047,.769,1.326):
            p.box(beam,(i*1.18,1.341,v),(1.2,.262,.048))
    p.bake('Counter lacquer',edge=.0028)
    p=Parts()
    rng=np.random.default_rng(3626)
    for j in range(4):
        z=-.017+j*.396
        p.box(slat,(0,1.334,z-.022),(6.9,.303,.044))
        p.box(amber,(0,1.405,z+.008),(6.9,.038,.018))
        skip=(lambda x: -1.217<x<1.217) if clock and j==1 else None
        sake_row(p,rng,ceramic,brass,labels,dark,-2.491,2.61,z,1.29,1,skip)
    p.bake('Shelf | pottery')
    for j in (-3,-1,1,3):
        x=(.463 if clock else .627)*j
        z=.752 if clock else .567
        lamps((x,.922,z),shade,ink,r=.108 if clock else .161)
        dot(s,'Cedar light',(x,.651,z-.073),5.25,.12)
    for j in (-1,1):
        lamp(s,'Shelf',(-.784*j,.753,.774),(-.293*j,1.241,.22),15,(.171,1.148),(1.,.557,.247))
    lamp(s,'Counter light',(-.821,-.461,.742),(0,0,.137),39,(.31,.729),(1.,.696,.367))
    lamp(s,'Cold strip',(.742,-.239,.468),(0,0,.129),16,(.123,.752),(.607,.814,1.))
    lamp(s,'Amber strip',(.023,.467,.589),(0.,0.,.111),28,(.514,.142),(1.,.582,.198))
    if not till:
        lamp(s,'Pendant',(.031,.31,1.51),(0.,0.,0.),16,.8,(1.,.561,.411))
    return oak,brass,dark


def stein(parent,where,angle=0,empty=False):
    root=blank('Izakaya | stein',parent)
    mug=Stein(SimpleNamespace(who='Lead'),SimpleNamespace(index=0),'.R',root)
    root.rotation_euler.z=angle
    root.location=np.asarray(where)-zr(angle)@mug.center+[0.,0.,mug.z*.001]
    if empty:
        for child in list(root.children):
            if child.name.startswith(('Head','Carbonation','Foam','Sunlit')):
                bpy.data.objects.remove(child,do_unlink=True)
    return root,mug


class Stream:
    """Ballistic discharge in metres, tangent-conserving at entry, varying cross-section."""
    def __init__(self,tint,light,kind='Brew'):
        self.surface=mat(kind,tint,.135,.38,coat=.512,emit=light)
        bs=self.surface.node_tree.nodes['Principled BSDF']
        setv(bs,Transmission_Weight=.33,IOR=1.334)
        self.surface.cycles.emission_sampling='NONE'
        self.ob=geom(kind+' | column',tube(vec(0,0,np.linspace(0,1,72)),.006,18,axis=(0,1,0)),grid(72,18,True,True),self.surface)
        self.beads=[]
        p=Parts()
        for j in range(5):
            p.oval(self.surface,(0.,0.,0.),(.0035,.0035,.005),16,10)
            self.beads.append(p.bake(kind+' | drips')[0])

    def flow(self,t,q0,q1,velocity,r,open_at,close_at):
        fall=max(.002,q0[2]-q1[2])
        span=(sqrt(velocity[2]**2+19.62*fall)+velocity[2])/9.81
        a=max(0.,min(t-close_at,span))
        b=max(0.,min(span,t-open_at))
        self.ob.hide_render=(b-a)<.001
        if not self.ob.hide_render:
            v=np.linspace(a,b,72)
            u=v/span
            traj=np.asarray(q0)+v[:,None]*velocity-vec(0.,0.,4.905*v*v)
            err=q1-traj[-1] if b==span else np.zeros(3)
            theta=41*t-9*u
            traj+=err*u[:,None]**1.63+vec(.00081*np.cos(theta),.00065*np.sin(theta*.89),0.)*u[:,None]
            size=r*np.sqrt(max(.28,np.linalg.norm(velocity))/np.maximum(.28,np.linalg.norm(velocity-vec(0.,0.,9.81*v),axis=1)))
            size*=np.clip((t-open_at-v)*17,.1,1)*np.clip((close_at-t+v)*9,.09,1)*(1+.047*np.cos(theta*1.37))
            setco(self.ob.data.vertices,tube(traj,size,18,axis=(0,1,0)))
            self.ob.data.update()
        for j,ob in enumerate(self.beads):
            dt=t-close_at-(j+1)*.061
            ob.hide_render=not (0<dt<span)
            if not ob.hide_render:
                ob.location=q0+np.asarray(velocity)*dt+vec(.004*sin(j),.0021*cos(j),-4.905*dt*dt)
                ob.scale=(1-j*.127,)*3


def tap_action(w):
    t=Performance(w,'05','Host','28d',lambda u:u*.031)
    t.locate((-.514,.337,-.85),90)
    sec=t.t
    tilt=-.51*(sweep(sec,.049,.439)-sweep(sec,3.546,3.955))
    t.valve=tilt
    free=t.at('Arm.L')+vec(.074,-.082+.023*np.sin(t.phase),-.427)
    t.solve_arm(1,free,roll=15.,direction=[-.072,-.349,-.97],pole=[.23,.83,-.41])
    R=yr(tilt)@zr(pi/2)
    post=vec(0.,.028,.319)+mul(R,vec(0,0,.118))
    inv=np.linalg.inv(t.world)
    t.amber(-1,point(inv,post),inv[:,:3,:3]@R,pole=[-.32,.14,-1.])
    return t


class Draft:
    def __init__(self,shot,work=None,preview=False):
        self.shot=shot
        self.s,self.cam=setup(shot,(.138,.074,.052),-.872)
        self.s['glow']=1.679
        oak,brass,black=bar(self.s,back=.147)
        chrome=surface('Beer tap | chrome','ced6e0',.136,.934,.179,scale=52,amp=.000032,strength=.076)
        ebony=wood('Handle | ebony','1a0c11','612510',(83,52,1.341),.197)
        iv=mat('Porcelain finial','eee0bc',.246,coat=.526)
        p=Parts()
        p.local((.142,.028,0))
        p.lathe(chrome,[(0,.067),(.004,.067),(.008,.064),(.011,.056),(.031,.048),(.039,.044),(.314,.044),(.317,.041),(.326,.035),(.336,.034)])
        for z,r in [(.011,.056),(.042,.044),(.054,.044),(.257,.044),(.274,.044),(.33,.034)]:
            p.ring(brass,(0,0,z),r,.0022)
        p.oval(chrome,(0,0,.319),(.048,.049,.049),36,24)
        p.local((.142,.028,.319),yr(-pi/2))
        p.lathe(chrome,[(.036,.03),(.05,.032),(.068,.032),(.073,.026),(.124,.026),(.132,.03),(.148,.03)])
        for z in [.058,.061,.109,.114,.119,.139]:p.ring(brass,[0,0,z],.031 if z<.09 or z>.12 else .026,.0014)
        p.local((0,.028,.319))
        p.oval(chrome,(0,0,0),(.036,.036,.036),42,26)
        p.lathe(chrome,[(-.076,.012),(-.073,.014),(-.061,.015),(-.055,.019),(-.049,.021),(-.036,.023),(-.02,.024)])
        p.lathe(black,[(-.077,.011),(-.076,.011)])
        p.ring(brass,(0,0,-.057),.019,.0017)
        for j in [-1,1]:p.oval(brass,[0,.036*j,0],(.014,.004,.014),18,12)
        p.bake('Tap')
        p=Parts()
        self.lever=blank('Tap | pull',loc=(0,.028,.319))
        p.lathe(chrome,[(0,.011),(.079,.011),(.086,.016)])
        p.lathe(ebony,[(.061,.012),(.069,.015),(.136,.015),(.167,.022),(.175,.021)])
        p.lathe(iv,[(.164,.022),(.182,.024),(.198,.013),(.201,.003)])
        p.ring(brass,(0,0,.067),.018,.0015)
        p.ring(brass,(0,0,.163),.025,.0027)
        p.bake('Valve',self.lever)
        self.players=Troupe(self.s,work,preview)
        self.host=tap_action(work)
        self.players.add(self.host,sleeve=True,drinks=False)
        self.root,self.mug=stein(None,(0.,.012,.0003),.069)
        self.flow=Stream('ed9014',.392)
        self.drink={}
        for ob in self.root.children:
            for name in ('Sunlit','Carbonation','Head | meniscus','Head | bubbles','Head | pour','Foam | collar'):
                if ob.name.startswith(name):self.drink[name]=ob
        assert len(self.drink)==6
        self.head=self.drink['Head | pour']
        co=np.empty((len(self.head.data.vertices),3),dtype='f')
        self.head.data.vertices.foreach_get('co',co.ravel())
        self.form=co.astype(float)
        p=Parts()
        p.local((0.,.012,-.00025))
        for j in range(-10,11):
            p.box(chrome,[.0088*j,.007,0],(.00512,.181,.00065))
        p.ring(brass,(0,0,.00036),.081,.00092)
        p.bake('Rinse grate',edge=.00022)
        self.fizz=[]
        rng=np.random.default_rng(1382)
        froth=mat('Splash','fff4da',.29,emit=.117)
        for j in range(14):
            p=Parts()
            for k in range(9):
                z=rng.random()*.103
                a=rng.random()*tau
                size=rng.uniform(.00049,.00161)
                p.oval(froth,[.047*cos(a),.047*sin(a),z],(size,size,size*1.15),7,6)
            self.fizz.append(p.bake('Nucleation')[0])

    def goto(self,i,u):
        self.players.pose(i)
        t=(i-1)/25.
        self.lever.rotation_euler.y=self.host.valve[i-1]
        v=max(0.,min(1.,(t-.346)/3.681))
        height=.003+.143*(v*.82+ease(v)*.18)
        lift=.022*ease(v,.007,.163)+.01*ease(v,.679,.984)-.006*ease(t,4.03,4.58)
        top=.012+height
        begin=ease(t,.274,.396)
        x=self.mug.center[0]
        for kind,o in self.drink.items():
            o.hide_render=begin<.025
            if kind in ('Sunlit','Carbonation'):
                o.scale.z=height/.1493
                o.location.z=-.077*(1.-o.scale.z)
            elif kind=='Head | meniscus':
                o.location.z=top-.1593
            else:
                o.scale.z=.138+lift*18.37
                o.location.z=top-.089+lift*.26-.088*o.scale.z
                k=.501+.427*ease(v,.001,.067)+.079*ease(v,.681,1.)
                o.location.x=x*(1-k)
                o.scale.x=o.scale.y=k
                if kind=='Foam | collar':o.hide_render=v<.914
        ripple=1-ease(t,3.969,4.531)
        vtx=self.form.copy()
        r=np.hypot(vtx[:,0]-x+.004,vtx[:,1]-.012)
        turbulence=.00225*np.sin(r*311-22*t)*np.exp(-r*22)-.0127*np.exp(-(r/.012)**2)
        vtx[:,2]+=ripple*turbulence*np.clip((vtx[:,2]-.091)/.019,0.,1.)
        setco(self.head.data.vertices,vtx)
        self.head.data.update()
        self.flow.flow(t,vec(0,.028,.243),vec(-.004,.023,top-.003),vec(-.019,-.042,-.754),.0099,.161,3.843)
        for j,o in enumerate(self.fizz):
            h=(.141*j+.267*t)%1.
            o.location=(.002*sin(t*7+j),.013,.013+h*.947*height)
            o.scale.z=.96*(1-h)*height/.103
            o.hide_render=v<.04 or h>.957
        if i<18:
            a=(i-1)/16.
            point_camera(self.cam,lerp((.029,-.822,.336),(.012,-.772,.33),a),(-.007,.016,.392-.069*ease(a)),53.1,3.14,(-.01,.021,.398-.096*a))
        elif i<=73:
            a=(i-18)/55.
            point_camera(self.cam,lerp((-.064,-1.051,.22),(-.047,-.971,.19),a),(.037,.016,.181),49.442+1*a,3.22,(.001,.014,.117+.081*v))
        else:
            a=(i-74)/42.
            point_camera(self.cam,lerp((-.114,-.517,.307),(-.041,-.463,.258),a),(0.,.013,.161+.011*a),73.1+2*a,5.213,(-.004,-.002,.168))

    def close(self):self.players.close()



def midnight(work):
    t=Performance(work,'08','Host','28d',lambda u:.012+.173*u)
    t.locate((-.588,.811,-.867),12.)
    u=t.u
    wait=sweep(u,.313,.681)
    laugh=pulse(u,.261,.364,.586,.936)
    t.sway(6*wait,-5+9*wait+1.27*np.sin(u*23),1.35*np.cos(u*8.16))
    t.head(5.+17.1*wait,-7.-15.4*sweep(u,.586,.859)+3*np.sin(u*23),3.62*wait+2*np.sin(u*11),.23)
    from players import blink
    t.acting(smile=.366+.473*wait,cheek=.32+.461*laugh,jaw=.161+(.34+.124*np.sin(23*u))*laugh,
             round=.063,blink=np.maximum(blink(u,.137,.376,.83,width=.025),laugh*.418),
             look_x=.136+.251*sweep(u,.216,.411),look_up=-.091-.257*wait,
             brows=.072+.26*wait,asym=.161*np.sin(u*18.))
    sh=t.at('Arm.R')
    t.solve_arm(-1,sh+vec(-.088,-.166-.064*np.cos(12*u),-.371),direction=[-.025,-.74,-.58],
                roll=-12,pole=[-.519,.248,-.71])
    # The towel follows the palm rather than sliding under the hand.
    h=Hand(t.who,1,'08',t.F).perform(gesture=True)
    inv=np.linalg.inv(t.world)
    wrist=vec(-.355+.082*np.cos(16.7*u),.511+.018*np.sin(16.7*u),.073+.002*np.sin(11*u))
    dest=unit(vec(-.036+.076*np.sin(u*16.7),-.981,-.261))
    basis=frame(-dest,np.cross([0.,0.,1.],-dest))
    palm=inv[:,:3,:3]@basis@h.B
    # Ease each pad onto the towel at its own height, keeping the segment lengths.
    from joints import length
    for d in range(1,5):
        mcp=wrist+mul(basis,h.p[d,0])
        links=length(np.diff(h.p[d],axis=0))
        drop=(.023-mcp[:,2])/sum(links)
        fan=(2.447-d)*.063
        start=h.paths[:,d,0]
        curve=np.array([.087,.013,-.154])
        curve-=np.dot(links,curve)/sum(links)
        horizontal=unit(vec(dest[:,0]+fan,-1.,0.))
        for j,L in enumerate(links):
            q=np.clip(drop+curve[j],-.942,.942)
            ray=horizontal*np.sqrt(1-q*q)[:,None]+vec(0.,0.,q)
            start=start+L*mul(T(basis),ray)
            h.paths[:,d,j+1]=start
    # The thumb rests across the seam.
    for j in range(3):
        v=np.diff(h.p[0],axis=0)[j]
        ray=unit(vec(-.814,-.541,-.135-.12*j))
        h.paths[:,0,j+1]=h.paths[:,0,j]+length(v)*mul(T(basis),ray)
    mats={k:inv[:,:3,:3]@basis@R for k,R in h.rotations().items()}
    t.solve_arm(1,point(inv,wrist),palm=palm,hand_map=mats,pole=[.723,.254,-.513],twirl=12)
    t.towel=t.world_at('Finger.3.1.L',1)
    return t


class LastCall:
    """Three and a half hours before midnight played across one verse."""
    def __init__(self,shot,work=None,preview=False):
        self.s,self.cam=setup(shot,(.212,.103,.069),-.763)
        self.s['glow']=1.287
        oak,brass,dark=bar(self.s,clock=True)
        p=Parts()
        center=(0.,.963,.547)
        p.local(center,xr(pi/2))
        paper=mat('Enamel clock face','ffe6ab',.357,.267,coat=.276)
        ink=mat('Numerals','3a1e17',.436)
        red=mat('Seconds','9f140c',.199,coat=.28)
        frame=wood('Rosewood','391111','924327',(16,77,9),.254)
        p.lathe(frame,[(-.118,.24),(-.091,.259),(-.019,.261),(-.006,.254),(.008,.247),(.009,.239),(.0,.237)],n=104)
        p.lathe(paper,[(.004,.213),(.011,.233)],n=104)
        for z,r,s in [(0.,.253,.003),(.012,.236,.0034),(.012,.182,.0008)]:
            p.ring(brass,(0.,0.,z),r,s,120)
        for j in range(60):
            a=j*tau/60
            L=.009 if j%5 else .016
            p.box(ink,[.218*sin(a),.218*cos(a),.0117],[.0021 if j%5 else .0054,L,.002],zr(-a))
            if not j%5:label(str(j//5 or 12),ink,np.array(center)+[.193*sin(a),-.0123,.193*cos(a)],.101)
        label('乾 杯',ink,np.array(center)+[0,-.0125,.064],.046,serif=True)
        p.oval(brass,[0.,0.,.032],(.017,.017,.009))
        for obj in p.bake('Last orders'):
            for poly in obj.data.polygons:
                if len(poly.vertices)>6:poly.use_smooth=False
        self.players=Troupe(self.s,work,preview)
        t=midnight(work)
        self.players.add(t,detail=.6)
        self.towel=blank('Tenugui')
        self.contact=t.towel
        cotton=mat('Ivory towel','f9e5b9',.643,sheen=.373,bump=(153,.32,.00047))
        p=Parts()
        for k in range(3):
            p.oval(cotton,(.007*cos(2*k),0.,.005+.005*k),(.137,.081,.006+.002*k),40,14,zr(.13*sin(k)))
        p.bake('Tenugui',self.towel)
        for j,caption in enumerate(('本日限定','牛すじ煮','焼き鳥','枝豆','冷やっこ','だし巻き')):
            x=.763+j*.092
            p.local([x,1.21,.546],yr(.033*sin(j*8)))
            p.box(paper,(0,0,0),(.079,.014,.312+.037*cos(j)))
            label(caption,ink,(x,1.201,.561),.101,vertical=True,serif=True,spacing=.516)
        p.bake('Daily specials',edge=.0017)
        self.hands=[]
        for j,(L,w,m) in enumerate([(.139,.0114,dark),(.177,.008,dark),(.209,.0038,red)]):
            root=blank(('Hours','Minutes','Seconds')[j],loc=np.asarray(center)+[0.,-.018-.0051*j,0.])
            p=Parts()
            p.rod(m,[0.,0.,-.031],[0.,0.,L],w*.518,12)
            p.oval(m,(0,0,L*.755),(w*.821,w*.29,L*.236))
            if j!=2:p.rod(brass,(0,-w*.579,.026),(0,-w*.579,L*.936),w*.097,7)
            else:p.oval(red,(0,0,-.03),(.0073,.0038,.0073))
            p.bake('Clock | '+root.name,root)
            self.hands.append(root)
        # A single glass is instanced to retain identical fluting on the entire order.
        self.mugs=[]
        seats=[(-.433,.221,.19),(.478,.198,2.961),(.166,.215,2.21),
               (-.216,.203,.47),(.376,-.038,3.06),(-.328,-.051,.18),(.002,.249,1.328),
               (-.472,-.202,-.137),(.528,-.216,3.26),(.167,-.004,2.112),(-.138,-.048,.987)]
        rng=np.random.default_rng(1672)
        froth=mat('Foam lace','fff2bd',.457,sss=.018)
        dregs=mat('Last sip','ea931b',.161,coat=.32,emit=.314)
        self.times=[-.131,.053,.191,.247,.364,.498,.576,.686,.756,.838,.891]
        for k,(x,y,a) in enumerate(seats):
            root=blank('Order '+str(k+1),loc=(x,y,.0))
            root.rotation_euler.z=a
            if k==0:
                ste,mug=stein(root,(0.,0.,.0001),empty=True)
            else:
                other=ste.copy()
                bpy.context.scene.collection.objects.link(other)
                other.parent=root
                for ob in ste.children:
                    if not ob.hide_render:
                        cp=ob.copy()
                        bpy.context.scene.collection.objects.link(cp)
                        cp.parent=other
            p=Parts()
            height=rng.uniform(.014,.028)
            p.lathe(dregs,[(.009,.045),(height,.0485)])
            for j in range(rng.integers(2,6)):
                z=rng.uniform(.025,.174)
                theta=rng.uniform(0,tau)
                a0=np.linspace(theta,theta+rng.uniform(.47,3.01),46)
                r=.049+.002*smooth((z-.023)/.085)
                p.cord(froth,vec(r*np.cos(a0),r*np.sin(a0),z+.008*np.sin(a0)+.001*np.cos(a0*16)),
                       .00069+.00057*np.sin(28*a0),6)
            p.ring(froth,(0.,0.,height),.048,.00144)
            p.bake('Foam rings',root)
            self.mugs.append((root,x,y,a))
        from snacks import plate,beans
        blue=mat('Indigo sleeve','1f3c62',.24)
        green=mat('Salted pods','96b12e',.56)
        p=Parts().local([.002,-.169,.0003])
        shelf=plate(p,.102,True,paper,blue,brass)
        beans(p,rng,shelf,green)
        p.bake('Edamame')
        lamp(self.s,'Dial',(.032,.195,.809),(0.,.937,.529),13.76,.611,(1.,.823,.611))

    def goto(self,i,u):
        self.players.pose(i)
        self.towel.location=(*self.contact[i-1,:2],.0)
        self.towel.rotation_euler.z=.211*sin(16.7*u)
        span=(.778*ease(u,.029,.94)+.222*u)
        v=(20.+23/60)+span*(3+32/60)
        for o,r in zip(self.hands,[v/12,v,(8+2.6*v)]):o.rotation_euler.y=r*tau
        for (root,x,y,a),when in zip(self.mugs,self.times):
            t=(u-when)*4.92
            for ob in root.children_recursive:ob.hide_render=t<0.
            if t>=0.:
                direction=1. if x<0 else -1.
                root.location=(x-direction*.19*(1-ease(t,0.,.279)),y+.023*(1-ease(t,0.,.262)),
                               .318*(1-ease(t,0.,.173))+.007*abs(sin(t*31.117))*max(0.,1-t/.341))
                root.rotation_euler.z=a+.256*direction*(1-ease(t,0.,.307))
        focus=lerp((0.,.932,.539),(0.,.064,.161),ease(u,.686,.923))
        point_camera(self.cam,lerp((-.069,-1.271,.357),(.054,-1.216,.344),u),
                     (-.062,.183,.31-.028*ease(u,.676,1.)),32.49+u*.66,4.47,focus)

    def close(self):self.players.close()


def decant(work,origin=(.446,.407,-1.013),heading=-16.04,twist=.17,pole=(-.225,.325,-.901),s=-1):
    t=Performance(work,'25','Lead','28d',lambda u:.01+.056*u)
    t.locate(origin,heading)
    u=t.u
    # Orienting the pot about the lip lets the last drop fall clear of the rim.
    pour=sweep(u,.018,.248)-sweep(u,.752,.956)
    angle=deg(-67.-42.*pour+1.11*np.sin(t.phase*2))
    neck=yr(angle)@zr(twist)
    lip=vec(.018+.068*(1-pour)+.003*np.sin(t.phase),.011+.006*np.sin(9*u),.161+.048*(1-pour)+.005*np.cos(7*u))
    inv=np.linalg.inv(t.world)
    post=lip-mul(neck,vec(0.,0.,.062))
    t.amber(s,point(inv,post),inv[:,:3,:3]@neck,pole=np.asarray(pole))
    t.pot=t.world@t.props[side(s)]
    t.lip=point(t.pot,vec(0.,0.,.062))
    return t


class Sake:
    def __init__(self,shot,work,preview=False):
        self.s,self.cam=setup(shot,(.098,.067,.054),-1.125)
        self.s['glow']=1.351
        oak,brass,black=bar(self.s,back=.147)
        self.players=Troupe(self.s,work,preview)
        self.t=t=decant(work)
        self.players.add(t,sleeve=True,drinks=False)
        self.root=blank('Tokkuri')
        p=Parts()
        ceramic=surface('Arita white','f5edd8',.237,coat=.603,scale=96.,amp=.00016,strength=.39)
        blue=surface('Cobalt glaze','182b61',.221,coat=.616,scale=112.,amp=.00011)
        gilt=surface('Lampblack and gold','ffbf3a',.19,.727,.413,scale=369.,amp=.00013,strength=.061)
        p.lathe(ceramic,[(-.153,.026),(-.154,.034),(-.15,.039),(-.142,.042),(-.112,.044),(-.094,.043),
                          (-.081,.041),(-.073,.035),(-.064,.024),(-.059,.018),(-.051,.013),(-.046,.012),
                          (.036,.0123),(.045,.013),(.052,.016),(.058,.021),(.061,.0202),(.062,.019),
                          (.062,.016),(.057,.014),(.05,.011),(.039,.009),(.021,.009)],n=72)
        p.lathe(blue,[(.052,.0163),(.057,.0208),(.058,.0213),(.061,.0205),(.0622,.0191),
                      (.0623,.016),(.058,.0141),(.051,.0101),(.041,.0086)],n=72)
        p.lathe(black,[(.035,.0086),(.042,.008)],n=54)
        for z,r in [(.046,.0134),(.05,.015),(.0617,.0201),(-.137,.0426),(-.147,.0406)]:
            p.ring(gilt,(0.,0.,z),r,.000781,72)
        p.bake('Porcelain flask',self.root)
        p=Parts()
        small=surface('Crackle white','f6e7d7',.321,coat=.347,scale=122.,amp=.000291,strength=.391)
        dark=mat('Kiln freckles','733820',.421)
        lip=[(.0,.021),(.001,.025),(.004,.025),(.0051,.031),(.007,.033),(.013,.0346),(.029,.036),(.049,.038),(.068,.0394),(.072,.0399),(.0736,.0403)]
        p.lathe(small,lip+[(.0744,.0396),(.0747,.037),(.073,.036),(.064,.0358),(.016,.031),(.011,.03),(.009,.024),(.009,.001)],n=114)
        p.ring(blue,(0.,0.,.005),.03,.00061,96)
        p.ring(gilt,(0.,0.,.0739),.0393,.00066,102)
        rng=np.random.default_rng(396)
        def wall(theta,h,raise_by=.0):
            r=np.interp(h,*np.array(lip).T)+raise_by
            return vec(np.cos(theta)*r,np.sin(theta)*r,h)
        for j in range(352):
            a=rng.random()*tau
            z=rng.uniform(.008,.073)
            r=.000071+.00031*rng.random()**3.
            p.oval(dark,wall(a,z),[r,r,r*.67],6,4)
        def seam(nodes,width):
            prev=None
            pts=[]
            for vertex in nodes:
                if prev is not None:
                    for t in np.arange(0.,1.,.2):
                        pt=lerp(prev,vertex,t)+rng.normal(0,[.0091,.00032])*sin(t*pi)
                        pts.append(wall(*pt,.00017))
                prev=vertex
            pts.append(wall(*nodes[-1],.00017))
            path=np.array(pts)
            p.cord(gilt,path,width*rng.uniform(.71,1.26,len(path)),10,axis=(0,1,0))
        branches=[([(-3.62,.047),(-3.02,.039),(-2.81,.043),(-2.42,.031),(-2.31,.032),
                     (-2.04,.021),(-1.71,.033),(-1.556,.028),(-1.207,.043),(-.921,.041),(-.54,.053),(-.17,.048),(.369,.051)],.00117),
                  ([(-2.42,.031),(-2.34,.048),(-2.413,.053),(-2.164,.068),(-2.227,.074)],.00088),
                  ([(-1.556,.028),(-1.493,.023),(-1.511,.017),(-1.734,.008),(-1.759,.0057)],.000619),
                  ([(-1.207,.043),(-1.123,.049),(-1.227,.058),(-1.092,.074)],.00128),
                  ([(-1.227,.058),(-1.451,.059),(-1.582,.063),(-1.741,.061)],.000498),
                  ([(-.54,.053),(-.46,.029),(-.18,.021),(-.196,.008)],.00075)]
        for nodes,width in branches:seam(nodes,width)
        p.bake('Kintsugi | ceramic')
        self.stream=Stream('d7e3fb',.037,'Rice wine')
        water=self.stream.surface
        setv(water.node_tree.nodes['Principled BSDF'],Roughness=.063,Transmission_Weight=.736)
        self.a=np.linspace(0,tau,98,endpoint=False)[None,:]
        self.r=np.linspace(.0004,.0357,33)[:,None]
        top=vec(self.r*np.cos(self.a),self.r*np.sin(self.a),.022)
        self.water=geom('Surface | rings',top,grid(33,98,True,False),water)
        self.fleck=lamp(self.s,'Gold glint',(-.24,-.207,.108),(0,0,.04),1.27,(.013,.146),(1.,.866,.481))
        self.fleck.light_linking.receiver_collection=bpy.data.collections.new('Gold leaf')
        for o in self.s.objects:
            if o.name.startswith('Kintsugi | Lampblack'):self.fleck.light_linking.receiver_collection.objects.link(o)
        self.edge=lamp(self.s,'Bottle rim',(-.189,.341,.315),(.071,.021,.116),7.47,(.031,.366),(.833,.912,1.))
        self.beads=[]
        for j in range(17):
            p=Parts()
            r=rng.uniform(.00061,.00184)
            p.oval(water,[0.,0.,0.],[r,r,r*1.33],10,7)
            self.beads.append(p.bake('Sparkling drop')[0])

    def goto(self,i,u):
        self.players.pose(i)
        sec=(i-1)/25.
        k=i-1
        m=self.t.pot[k]
        self.root.matrix_world=Matrix(m.tolist())
        axis=m[:3,2]
        spout=self.t.lip[k]+unit(axis*axis[2]-[0.,0.,1.])*.014
        gain=ease(u,.221,.837)
        fresh=ease(u,.223,.312)*(1.-ease(u,.839,1.))
        h=.021+.044*gain
        flow=vec(-.114,0.,-.222)
        self.stream.flow(sec,spout,vec(.003,.006,h-.003),flow,.00591,.827,3.503)
        r=self.r*(.895+.1*gain)
        x,y=r*np.cos(self.a),r*np.sin(self.a)
        d=np.hypot(x-.003,y-.006)
        crown=.00114*np.sin(552*d-31*sec)*np.exp(-d*21)-.00427*np.exp(-(d/.0051)**2)
        setco(self.water.data.vertices,vec(x,y,h+crown*fresh+.0013*(r/.036)**12))
        self.water.data.update()
        for j,ob in enumerate(self.beads):
            a=(sec*3.91+j*.2417)%1.
            beta=9.14172*j
            ob.hide_render=not (.238<u<.807 and a<.372 and (h>.047 or j%3==0))
            if not ob.hide_render:
                v=.004+.062*a
                ob.location=(.003+cos(beta)*v,.006+sin(beta)*v,h+a*(.391+.104*cos(j)-1.612*a))
        from studio import aim as point_light
        self.fleck.location.x=-.293+.61*u
        point_light(self.fleck,(0.,-.03,.038))
        pos=lerp((-.092,-.737,.246),(.056,-.606,.235),u)
        target=lerp((.042,.008,.111),(.016,.003,.084),.47*u+.53*ease(u))
        point_camera(self.cam,pos,target,54+5.32*u,6.1,lerp(spout,(.009,-.022,.054),ease(u,.131,.518)))
    def close(self):self.players.close()
