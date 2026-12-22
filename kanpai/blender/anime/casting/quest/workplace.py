"""The Tokyo office, its windows and practical props. Positions are in metres."""
from stage import *
from horizon import sky, street, tower
from players import Performance, Troupe, pulse, sweep, blink, track, cross, deg
from joints import mul,point,rigid,T,frame,aim,lowpass
from bones import side
from handpose import Hand


def pad(p,m,center,size,r=.012,bevel=.002,rot=None):
    """A plate with a rolled, rounded edge. Long side lies in XY."""
    half=np.asarray(size[:2])*.5
    r=min(*half,r)
    z=.5*size[2]
    b=min(bevel,.99*z,.99*r)
    a=np.arange(4)[:,None]*pi/2
    v=(a+np.linspace(-pi/2,0,6)).reshape(-1)
    uv=np.stack((np.cos(v),np.sin(v)),1)
    q=np.sign(np.stack((np.cos(a-pi/4),np.sin(a-pi/4)),-1)).repeat(6,axis=1).reshape(-1,2)
    xy=q*(half-r)
    hull=[]
    for sign,arc in ((-1,[pi/2,.84,0]),(1,[0,.84,pi/2])):
        for u in arc:
            edge=xy+(r-b+b*cos(u))*uv
            hull.append(vec(*edge.T,sign*(z-b+b*sin(u))))
    verts=np.asarray(hull)
    p.panel(m,(verts if rot is None else verts@rot.T)+center)


def plant(at,scale=1.,seed=149,clay='7fb6b2',parent=None):
    p=Parts()
    pot=surface('Speckled clay',clay,.36,coat=.185,scale=91)
    loam=mat('Peat','47241b',.91)
    p.lathe(pot,[(0,.061),(.003,.067),(.009,.071),(.113,.089),(.121,.092),(.134,.091),
                 (.136,.089),(.136,.082),(.13,.08),(.113,.077)])
    p.ring(pot,(0,0,.012),.071,.002)
    p.lathe(loam,[(.108,.077),(.117,.078),(.12,.047)])
    rng=np.random.default_rng(seed)
    leaf=mat('Varnished leaf','ffffff',.37,.251,paint=True,coat=.213)
    stalk=mat('Leaf vein','a6ae58',.511)
    for j in range(21):
        a=j*2.4
        r=rng.uniform(.106,.213)
        h=.149+(j/21)**1.7*.291
        mid=rng.uniform(.26,.51)
        start=vec(.029*cos(a),.029*sin(a),.12)
        def axis(t):
            return start+vec(r*t**1.52*cos(a),r*t**1.52*sin(a),h*(1-(t-.64)**2/.41)+.082*t)
        t=np.linspace(0,1,18)
        p.cord(stalk,axis(t),.00112,6,axis=(cos(a),sin(a),0))
        v=np.linspace(-1,1,7)[None,:]
        u=np.linspace(.001,.999,14)[:,None]
        span=rng.uniform(.023,.048)*np.sin(pi*u)**.72
        verts=axis(mid+(1-mid)*u)+span[:,:,None]*vec(-v*sin(a),v*cos(a),abs(v)*(.44-.34*u)+v*.21*np.sin(6*u+j))
        color=col(rng.choice(('608037','85aa39','2f6e31','4a9329','aac74b')))
        p.panel(leaf,verts,False,False,color=color*(1.5-.63*abs(v))[:,:,None])
    root=blank('Little rubber tree',parent,at)
    root.scale=(scale,)*3
    p.bake('Rubber tree',root)
    return root


def skyline(night,angle=0,building=True):
    sky(night)
    if building:
        for seed,y,x,h,w,d in [(780,42.,0.,-9.9,92.,6.1),(221,24.,-1.3,-6.9,64.,3.51),(742,15.2,0.,-4.26,47.,2.14)]:
            street(zr(angle)@[x,y,0.],h,angle,w,d,night,seed)
        tower(zr(angle)@[-6.1,28.8,-7.1],14.32,night)


def windows(night=False,angle=0.,depth=1.74,anchor=(0.,0.,0.),n=6,pitch=1.465,base=.591,city=True):
    p=Parts().local(np.asarray(anchor)+zr(angle)@[0.,depth,0.],zr(angle))
    side=mat('Window ash','425477' if night else 'd6d3c4',.42)
    frame=mat('Steel | curtain wall','263247' if night else '676d78',.298,metal=.43)
    bronze=mat('Metal inlay','987047' if night else 'c6ae85',.28,metal=.641)
    white=mat('Venetian blinds','b6c0c5',.416)
    trim=wood('Window sill','4d2f28','ab6b45')
    w=2*n*pitch+.15
    p.box(side,(0,0,base*.48),(w,.14,base))
    p.box(trim,(0,-.075,base),(w,.297,.036))
    p.box(frame,(0,-.056,.063),(w,.054,.119))
    for dz in (.08,.107,2.068,2.201):
        p.box(frame,(0,-.04,dz+base),(w,.128,.025))
    for i in range(-n,n+1):
        x=i*pitch
        p.box(frame,(x,-.03,1.74),(.079,.126,2.364))
        p.box(bronze,(x-.034,-.103,1.74),(.004,.013,2.364))
        p.box(side,(x,-.106,1.74),(.037,.023,2.364))
        if i<n:
            y=-.164
            count=7+int(4.57+4.36*sin(i*3.9))
            for j in range(count):
                p.box(white,(x+pitch/2,y,base+2.288-.033*j),(pitch-.035,.047,.004),xr(.485))
            for dx in (.124,pitch-.124):
                p.rod(frame,[x+dx,y,base+2.29],[x+dx,y,base+2.29-.0327*count],.002)
            p.rod(frame,[x+.089,y,base+2.28],[x+.089,y,base+1.461],.002)
            p.oval(bronze,(x+.089,y,base+1.457),(.006,.006,.016))
    p.bake('Curtain wall',edge=.0015)
    if city:skyline(night,angle)


def studio(night,shot):
    s,cam=setup(shot,world=(.057,.084,.216) if night else (.477,.617,.876),exposure=-.73 if night else -.682)
    p=Parts()
    slate=mat('Walkway','353652' if night else '82746c',.529)
    oak=wood('Oak','74523f','d19c69',(.9,91.,7.2),.331)
    light=lit('Desk row','ffdfac',1.25 if night else 3.62)
    offwhite=mat('Plaster','77798b' if night else 'ede5d8',.662)
    p.box(slate,(0,0,-.06),(17,16,.118))
    for j in range(-22,23):
        p.box(oak,(-2.+(j%4)*.75,j*.179,-.026),(13.62,.178,.052))
    p.box(offwhite,(0,0,3.176),(16.99,14,.102))
    for j in range(-4,5):
        p.box(light,(1.4*j,0,3.112),(.084,9.11,.022))
    p.bake('Studio | floor',edge=.0008)
    return s,cam


class Desk:
    def __init__(self,s,night=False):
        self.night=night
        self.s=s
        self.dark=mat('ABS | charcoal','1e202f',.328)
        self.brass=mat('Brushed brass','d69046',.26,metal=.739)
        self.clay=surface('Porcelain','fdce82',.27,coat=.386,scale=51.)
        self.nib=mat('Gunmetal','6a7583',.29,metal=.494)
        self.paper=mat('Letters','ffeecc',.69)
        self.birch=wood('Oak writing surface','633a2d','c18952',(.841,72.,4.1),.28)
        self.gloss=mat('Varnish','222230',.245,metal=.23,coat=.57)
        self.denim=mat('Seat upholstery','2e4b64',.62,sheen=.54)
        self.ink=mat('Painter','ffffff',.536,.22,paint=True)
        self.z=.738

    def table(self,at=(0,-.701,0),width=2.5,depth=.805):
        p=Parts().local(at)
        z=self.z
        p.box(self.birch,(0,0,z-.028),(width,depth,.056))
        p.box(self.dark,(0,0,z-.077),(width-.14,depth-.151,.047))
        for side in (-1,1):
            for end in (-1,1):
                p.box(self.nib,(side*(width*.5-.127),end*(depth*.5-.062),.353),(.067,.059,.706))
                p.box(self.dark,(side*(width*.5-.127),end*(depth*.5-.062),.027),(.075,.063,.054))
        p.bake('Office | work table',edge=.004)

    def chair(self,origin=(0,0,0),heading=0):
        p=Parts()
        root=blank('Desk chair',loc=origin)
        root.rotation_euler.z=heading
        p.lathe(self.nib,[(.069,.052),(.11,.049),(.142,.041),(.167,.033),(.387,.033),(.422,.113)])
        pad(p,self.dark,(0,0,.409),(.501,.447,.055),.081,.023)
        pad(p,self.denim,(0,.012,.452),(.509,.456,.075),.076,.034)
        for sign in [-1,1]:
            p.rod(self.nib,[sign*.151,.182,.403],[sign*.15,.291,.879],.014)
        pad(p,self.dark,(0,.271,.751),(.491,.416,.051),.081,.022,xr(1.407))
        pad(p,self.denim,(0,.236,.749),(.49,.409,.067),.075,.032,xr(1.407))
        for j in range(5):
            p.local(rot=zr(j*tau/5))
            p.rod(self.nib,(0.,0.,.121),(.281,0.,.069),.024)
            p.oval(self.dark,(.281,0,.047),(.047,.038,.047))
        p.bake('Swivel',root)
        return root

    def hardware(self):
        p=Parts()
        pad(p,self.nib,(0,-.466,.745),(.359,.147,.014),.011,.003)
        for r in range(5):
            for j in range(15):
                if r==0 and 3<j<11:continue
                x=(j-7)*.0227
                pad(p,self.dark,(x,-.417-.023*r,.755),(.017,.017,.006),.003,.001)
                p.box(self.paper,(x-.003,-.419-.023*r,.7581),(.004,.001,.0003))
        pad(p,self.dark,(0,-.417,.755),(.151,.017,.006),.003,.002)
        p.oval(self.gloss,(-.237,-.457,.749),(.033,.058,.024),32,16)
        pad(p,self.nib,(-.05,-.85,.747),(.337,.183,.018))
        p.box(self.nib,(-.05,-.873,.894),(.081,.041,.281))
        p.bake('Terminals')
        p=Parts().local((-.103,-.782,1.081),zr(-.12)@xr(-.11))
        pad(p,self.dark,(0,0,0),(.68,.413,.034),.017,.007,xr(pi/2))
        film=mat('LCD deep blue','0d1422',.199,.36,coat=.53,emit=.92)
        p.box(film,(0,.0172,.003),(.647,.001,.373))
        p.box(self.nib,(0,.01735,-.195),(.041,.001,.004))
        p.bake('Screen')
        desk=blank('Display content')
        desk.location=(-.103,-.782,1.081)
        desk.rotation_euler=( -.11,0,-.12)
        p=Parts()
        self.led=[]
        for tone in ['19294e','4392df','66dfd2','fbc269','c1e9ff']:
            self.led.append(lit('LCD | '+tone,tone,2.68))
        p.box(self.led[0],(0,.018,.004),(.635,.0005,.364))
        p.box(self.led[1],(0,.0185,.161),(.632,.0005,.039))
        for j in range(7):
            p.box(self.led[4],(.281-.059*j,.019,.161),(.044,.0005,.008))
        rng=np.random.default_rng(94)
        for j in range(13):
            p.box(self.led[1],(.288,.019,.104-j*.02),(.028,.0005,.006))
            width=rng.uniform(.043,.23)
            p.box(self.led[4],(.25-.5*width,.019,.104-j*.02),(width,.0005,.004))
        for j in range(15):
            height=.049+.073*j/15+.027*cos(j*3.23)
            p.box(self.led[3 if j%4==0 else 2],(-.282+.0152*j,.019,.5*height-.083),(.011,.0005,height))
        p.bake('Display | sales',desk)
        self.ui=desk
        self.monitor=lamp(self.s,'Monitor glow',[-.09,-.627,1.038],(0,.013,1.17),10.8,(.561,.313),(.237,.591,1.))

    def still_life(self):
        p=Parts()
        rng=np.random.default_rng(71941)
        for k,x in enumerate((-.749,.721,.94)):
            y=-.692-.06*k
            z=self.z
            for j in range([4,6,8][k]):
                h=rng.uniform(.012,.045)
                p.local((x,y,z),zr(rng.normal(0,.12)))
                w=rng.uniform(.205,.231)
                p.box(self.paper,(0,0,h*.5),(w,.302,h-.0036))
                hue=col(rng.choice(['ab5841','4f7272','8ca480','715b73','ce9e6e','a09081']))
                p.box(self.ink,(0,0,.001),(w+.003,.304,.002),color=hue)
                p.box(self.ink,(0,0,h-.001),(w+.003,.304,.002),color=hue)
                p.box(self.ink,(w*.5+.001,0,h*.5),(.003,.304,h),color=hue)
                z+=h
        p.local([.324,-.558,self.z],zr(2.81))
        p.lathe(self.clay,[(.001,.037),(.002,.041),(.008,.043),(.088,.046),(.097,.045),(.099,.043),(.098,.041),(.092,.041),(.015,.039)])
        p.lathe(self.dark,[(.042,.041),(.045,.041)])
        a=np.linspace(-pi*.5,pi*.5,26)
        p.cord(self.clay,vec(.04+.033*np.cos(a),0.,.052+.029*np.sin(a)),.0065,12,axis=(0,1,0))
        p.local([-.435,-.776,self.z])
        p.lathe(self.brass,[(0,.043),(.002,.045),(.111,.044),(.112,.04),(.024,.039)])
        for j in range(8):
            v=np.array([.045*cos(j*4.),.051*sin(j*3.97),.177+rng.random()*.057])
            p.rod(self.nib if j%3 else self.brass,v*.22,v,.0058)
        p.bake('Night table | reports')
        plant((.561,-.918,self.z),1.077)


def overtime(w):
    t=Performance(w,'04','Lead','19',lambda x:.018+.696*x)
    u=t.u
    turn=sweep(u,.423,.812)
    sigh=pulse(u,.298,.545,.595,.811)
    t.locate((0,0,0),18.*turn)
    t.sway(6*turn,-8.91*turn-4.13*sigh,1.88*np.sin(7*u))
    t.head(2+19*turn,-9+16*turn+9*sigh,1.6*np.cos(11*u)-4*sigh,.094)
    t.acting(smile=.091+.366*sweep(u,.706,.991),brows=-.168+.386*turn,
             jaw=.034+.138*sigh,round=.17+.167*sigh,press=.24*(1.-turn),cheek=.118+.154*turn,
             blink=np.maximum(blink(u,.159,.774,width=.026),pulse(u,.39,.433,.542,.638)),
             look_x=-.194+.509*sweep(u,.489,.673),look_up=-.337+.671*sweep(u,.35,.701),
             asym=.062+.162*turn,wide=.064*turn)
    for sign in [-1,1]:
        rest=sweep(u,.36,.687) if sign==1 else sweep(u,.29,.613)
        shrug=pulse(u,.227,.417,.46,.633)
        dest=vec(sign*(.156+.08*rest),-.337+.245*rest,.819-.182*rest+.038*shrug)
        t.solve_arm(sign,dest,direction=vec(-.175*sign,-.824+.659*rest,-.317-.617*rest),
                    roll=-sign*65*(1-rest),amount=rest,shoulder=yr(-.228*sign*shrug)@zr(-.142*sign*shrug),
                    pole=vec(sign*.698,.428,-.691),twirl=sign*12*shrug)
    return t


class Overtime:
    def __init__(self,shot,work,preview=False):
        self.s,self.cam=studio(True,shot)
        self.s['glow']=1.519
        windows(True,pi,1.691,(-.482,.0,0.),pitch=1.307)
        # A return wall with lamps beyond the side of the desk.
        windows(True,pi/2,1.701,(0,-.343,0),n=3,pitch=1.51,city=False)
        street((-13.,-.87,0.),-4.16,pi/2,41.,2.177,True,737)
        street((-25.,-1.28,0.),-6.4,pi/2,49.,3.434,True,329)
        # Two distant trains travel on separate elevations below the window.
        self.trains=[]
        for j in (0,1):
            p=Parts()
            root=blank('Distant railway')
            light=lit('Carriage lights','ffc580' if j else '86beff',4.11)
            for k in range(25):
                p.box(light,((k-12)*.181,0,0),(.139,.026,.081))
            p.bake('Morning express',root)
            self.trains.append(root)
        self.desk=d=Desk(self.s,True)
        d.table()
        self.chair=d.chair()
        d.hardware()
        d.still_life()
        self.players=Troupe(self.s,work,preview)
        t=overtime(work)
        self.players.add(t)
        self.head=t.world_at('Skull',1)
        self.h=lowpass(self.head,31)
        lamp(self.s,'Last light',(-.78,-.883,1.873),(-.117,.013,1.),42,(.471,.68),(1,.583,.232))
        lamp(self.s,'Blue hour',(1.04,.732,2.29),(-.052,-.069,1.186),16.7,1.19,(.246,.423,1.))
        lamp(self.s,'Desk glow',(.818,-1.097,1.52),(.11,-.12,1.2),27.7,(.37,.58),(1.,.693,.39))
        lamp(self.s,'Bevel',(-1.027,.212,1.52),(.207,-.102,1.16),58,(.251,.763),(.231,.491,1.))

    def goto(self,i,u):
        self.players.pose(i)
        self.chair.rotation_euler.z=radians(18)*ease(u,.423,.812)
        for j,o in enumerate(self.trains):
            if not j:o.location=(-2.83+u*16.6,-11.1,.16)
            else:o.location=(-10.2,8.4-u*15.03,-.142);o.rotation_euler.z=pi/2
        d=self.desk
        g=1.-ease(u,.192,.239)
        for m in d.led:em(m,2.68*g)
        d.ui.hide_render=not bool(g)
        for ob in d.ui.children:ob.hide_render=g==0
        d.monitor.data.energy=g*10.8
        if i<=45:
            a=(i-1)/44.
            point_camera(self.cam,lerp((-.912,1.752,1.501),(-.766,1.542,1.488),a),
                         (-.12,-.491,1.17),46.+2*a,3.59,lerp((-.102,-.765,1.071),self.head[i-1],ease(a,.29,.817)))
        else:
            a=(i-46.)/71.
            point_camera(self.cam,lerp((1.182,-.461,1.177),(.948,-.546,1.209),a),
                         self.h[i-1]+[.044,-.079,.012],52+1*a,2.71,self.head[i-1]+[.065,-.085,.006])

    def close(self):self.players.close()


class Archive:
    """Individually bound reports flex as a stack around the moving support."""
    def __init__(self,height=9):
        self.root=blank('Client folders')
        p=Parts()
        rng=np.random.default_rng(717)
        self.volumes=[]
        linen=surface('Book linen','d89957',.354,scale=55,amp=.0003)
        paper=mat('Ivory paper','fff1d6',.601)
        ruled=mat('Page edge','866e58',.51)
        tab=mat('Tabs','ffffff',.561,paint=True)
        steel=mat('Staple','9d8b75',.251,metal=.74)
        ink=mat('Shorthand','746e61',.68)
        for j in range(height):
            height=rng.uniform(.024,.046) if j else .027
            root=blank('Account '+str(j),self.root)
            skew=0 if j==0 else rng.uniform(-.137,.137)
            x,y=rng.normal(0,.009,2) if j else (0.,0.)
            self.volumes.append((root,x,y,skew,height))
            hue=col(('17415d','b28c67','995549','497070','aba98d','a26345','5c637c','766357','497980')[j%9])
            p=Parts()
            p.box(paper,[0.,0.,height*.5],[.314,.224,height-.003])
            for z in rng.uniform(.0017,height-.0017,8):
                p.box(ruled,[.0,0.,z],[.31416,.22413,.00019])
            p.box(tab,[0.,0.,.0007],[.327,.233,.0014],color=hue)
            p.box(tab,[0.,0.,height-.001],[.327,.233,.002],color=hue)
            p.box(tab,[0.,-.1158,height*.5],[.327,.0022,height],color=hue)
            p.box(paper,[.037,-.117,height*.5],[.127,.0008,height*.591])
            for k in range(11):
                p.box(ink,[.089-k*.009,-.11758,height*.5],[.005,.0004,rng.uniform(.0014,.007)])
            p.box(linen,[0.,-.116,height-.0008],[.326,.004,.0035])
            for dx in [-.138,-.122]:
                p.box(steel,[dx,-.117,height*.5],[.003,.0024,height*.63])
            p.box(tab,[-.147,-.087,height*.48],[.118,.079,.0006],color=col('eaa54b' if j%2==0 else 'cb6354'))
            p.box(paper,[.015,.02,height+.0003],[.237,.126,.001])
            for k in range(5):
                p.box(ink,[-.016,.044-.015*k,height+.001],[.143-.03*(k%3),.0013,.0002])
            p.bake('Paper | binder',root,edge=.00039)

    def pose(self,M,v,lag=1.,limit=99):
        self.root.matrix_world=Matrix(M.tolist())
        z=0.
        for j,(o,x,y,angle,h) in enumerate(self.volumes):
            for ob in o.children:ob.hide_render=j>=limit
            o.location=(x+lag*(j*.0011)*sin(v*2.7-j*.234),y+lag*(j*.00176)*cos(v*4.07-j*.269),z)
            o.rotation_euler.z=angle+lag*.051*sin(v*2.96-.384*j)
            z+=h


class Years:
    """A continuous lateral track. A passing pillar masks the match between eras."""
    def __init__(self,shot,work,preview=False):
        from gait import steady
        self.s,self.cam=studio(True,shot)
        self.s['glow']=1.234
        windows(True,0.,2.433,(-.147,0.,0.),pitch=1.401)
        memories(self.s)
        self.players=Troupe(self.s,work,preview)
        self.t=t=steady(work)
        lead=self.players.add(t)
        self.glasses=spectacles(lead)
        self.path=t.world[:,0,3]
        self.stack=Archive()
        self.head=t.world_at('Skull',1)
        self.head_smooth=lowpass(self.head,26)
        self.transition=74
        self.pillar=self.path[self.transition-1]+1.391
        p=Parts()
        desk=Desk(self.s,True)
        for k in range(-3,4):
            desk.table((2.3*k,1.68,0.),2.246,.636)
            plant((2.3*k+.631,1.749,.741),1.164,k+34)
            for j in range(7):
                p.box(desk.paper,[2.3*k-.558,1.587,.751+.024*j],[.321,.237,.022],zr(.13*sin(4.*j+k)))
                p.box(desk.denim,[2.3*k-.558,1.587,.763+.024*j],[.324,.24,.002],zr(.13*sin(4.*j+k)))
            p.box(desk.nib,(2.3*k,1.654,.94),(.123,.024,.396))
            pad(p,desk.dark,(2.3*k,1.647,1.127),(.632,.378,.028),.023,.003,xr(pi/2))
            pad(p,desk.nib,(2.3*k,1.641,.744),(.227,.193,.012))
            lamp(self.s,'Reading light',(2.3*k+1.,1.229,1.797),(2.3*k+.441,1.618,.747),16,.557,(1.,.543,.204))
        p.bake('Third floor')
        metal=mat('Window stile','3b3442',.299,metal=.62)
        glaze=wood('Divider','3c1821','bc7957',(16.,69.,1.9),.235)
        amber=lit('Gap in wall','ffe1b7',5.27)
        p.local([self.pillar,-1.213,1.492])
        p.box(glaze,[0.,0.,0.],[.447,.184,3.106])
        for sign in [-1,1]:
            p.box(metal,[sign*.202,-.098,0.],[.024,.036,3.11])
            p.box(amber,[sign*.156,-.096,0.],[.011,.007,3.11])
        for j in range(-3,4):
            p.box(metal,[j*.037,-.098,0.],[.003,.019,3.11])
        p.bake('Time column',edge=.002)
        self.key=lamp(self.s,'Key',(.88,-.825,2.21),(0,0,1.47),47,.776,(1.,.816,.691))
        self.rim=lamp(self.s,'Neon',(-.68,.419,1.87),(0.,0.,1.47),81,(.162,.936),(.264,.674,1.))
        self.soft=lamp(self.s,'Lift',(-.581,-.713,1.323),(0.,0.,1.334),6.01,.903,(1.,.542,.183))

    def goto(self,i,u):
        self.players.pose(i)
        k=i-1
        now=i>=self.transition
        for ob in self.glasses:ob.hide_render=not now
        x=self.path[k]
        self.s['print_tone']=.814*(1.-ease(i,67,83))
        self.s.view_settings.exposure=-.463+.182*ease(i,67,87)
        self.stack.pose(self.t.stack[k],self.t.t[k],1.-.79*ease(u,.39,.633),1 if now else 9)
        self.key.delta_location.x=x
        self.rim.delta_location.x=x
        self.soft.delta_location.x=x
        closer=ease(i,82,129)
        camera1=[x+1.81-.526*closer,-1.639+.494*closer,1.419+.121*closer]
        target=[x+.216-.156*closer,.0,1.302+.218*closer]
        point_camera(self.cam,camera1,target,46.7+7*closer,3.81,self.head[k]+[.099,-.061,0.])
    def close(self):self.players.close()
