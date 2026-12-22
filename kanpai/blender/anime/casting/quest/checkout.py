"""Last call. Till and curling slip in front of the portrait wall."""
from stage import *
from art import dress
from location import load
from players import Troupe
from finale import till


def register(s):
    p=Parts()
    panel=wood('Cedar | shutter','472119','a85d2f',(47.5,27.1,.98),.449)
    top=wood('Lacquer | cedar','6a2c12','da8747',(1.,46.,31.),.221)
    dark=wood('Moulding','37161a','8b4223',(1.1,42.,19.),.377)
    charcoal=mat('Register | hammered iron','231f25',.357,metal=.38)
    steel=mat('Register | nickel','978372',.263,metal=.682)
    brass=mat('Register | copper','cc8446',.283,.427,metal=.775)
    letter=lit('Till | digits','9ff4a9',1.653)
    porcelain=mat('Register | porcelain','f6e6cb',.313,.442,coat=.36)
    x=-2.087
    p.box(dark,(x,-.074,.456),(1.78,.52,.951))
    p.box(top,(x,-.063,.974),(1.852,.599,.064))
    for j in range(13):
        p.box(panel,(x+(j-6)*.136,-.341,.447),(.133,.042,.798))
    for z in [.057,.836,.931]:
        p.box(dark,(x,-.37,z),(1.802,.051,.052))
    p.box(brass,(x,-.396,.902),(1.762,.007,.008))
    p.bake('Welcome | reception',edge=.006)
    p.local((-2.136,-.106,1.004),zr(-.067))
    p.box(charcoal,(0,0,.062),(.512,.322,.122))
    p.box(steel,(0,-.158,.068),(.462,.008,.052))
    p.box(brass,(0,-.166,.068),(.097,.021,.016))
    p.box(charcoal,(0,-.013,.194),(.462,.253,.173))
    p.box(brass,(0,-.139,.254),(.449,.006,.012))
    p.box(brass,(0,-.139,.197),(.088,.006,.043))
    p.box(charcoal,(.106,-.104,.322),(.067,.053,.166))
    p.box(steel,(.096,-.109,.416),(.294,.057,.102))
    p.box(charcoal,(.096,-.139,.416),(.283,.006,.089))
    for k in range(5):
        p.box(letter,(.028+k*.039,-.144,.413),(.023,.003,.034))
    for i in range(9):
        p.box(steel,(-.178+.044*i,.113,.246),(.031,.053,.061))
    p.bake('Mechanical register',edge=.0037)
    p.local((-1.765,-.178,1.007))
    p.lathe(brass,[(0,.058),(.005,.065),(.011,.064),(.036,.057),(.053,.042),(.061,.019)],n=31)
    p.rod(steel,[0.,0.,.059],[0.,0.,.079],.0047,13)
    p.oval(steel,[0.,0.,.08],[.019,.019,.006])
    p.local((-2.499,-.138,1.007))
    p.lathe(porcelain,[(0,.061),(.004,.071),(.121,.067),(.135,.059)],n=31)
    for i in range(5):
        p.rod(dark,[(i-2)*.011,0,.118],[(i-2)*.034,(i%2)*.023,.253+.016*(i%3)],.0072,9)
    p.bake('Call bell and pen jar')
    p.box(dark,(-2.673,-.674,.456),(.393,.327,.069))
    for k in [-1,1]:
        for j in [-1,1]:
            p.rod(panel,[-2.673+.16*j,-.674+.129*k,0.],[-2.673+.116*j,-.674+.097*k,.452],.024,10)
    p.bake('Folding stool')
    lamp(s,'Reflected bar light',(-1.889,-1.258,1.975),(-1.338,.37,1.211),47.,1.271,(1.,.717,.464))


class Bill:
    """A ruled receipt with one UV coordinate for distance down the stock.

    Geometry is bent along the moving roll. Print and barcode are deformed
    with the same map as the paper. Extra length curls along the floor.
    """
    def __init__(self,t):
        self.path=t.receipt
        self.top=blank('Thermal paper')
        self.meshes=[]
        paper=mat('Paper | thermal','fff6e1',.719)
        ink=mat('Thermal ink','3a2b2b',.69)
        terracotta=mat('Till | seal','ba3c2b',.61)
        label('お会計',ink,(0.,-.003,-.041),.068,serif=True,parent=self.top)
        label('乾杯',terracotta,(.058,-.003,-.101),.041,serif=True,parent=self.top)
        faces=[(.0,.0,.223,1.669)]
        self.printed(paper,faces,512)
        rng=np.random.default_rng(445)
        lines=[(0.,.071,.192,.003),(-.041,.088,.089,.006),(-.052,.106,.067,.003)]
        for k in range(42):
            q=.142+k*.033
            lines.append((-.052,q,rng.uniform(.053,.087),.006))
            lines.append((.064,q+.001,rng.uniform(.036,.058),.0064))
            if k%9==3:lines.append((0.,q+.016,.19,.0027))
        lines.append((0.,1.531,.191,.0064))
        for i in range(29):
            lines.append((-.078+i*.0054,1.559,rng.uniform(.0009,.00417),.059))
        self.printed(ink,lines,1,.00148)
        self.root=blank('Unrolling receipt')
        p=Parts()
        p.local((0.,0.,0.),yr(pi/2))
        p.lathe(paper,[(-.113,.037),(-.112,.042),(.112,.042),(.113,.037)],n=43)
        for k in [-1,1]:
            for i in range(4):p.ring(ink,(0.,0.,k*.113),.026-.005*i,.00058,31)
        p.bake('Receipt roll',self.root)
    def printed(self,stock,rectangles,n,depth=0.):
        x,y,w,h=np.array(rectangles).T
        vs=vec(x[:,None,None]+w[:,None,None]*np.array([-.5,.5])[None,None,:],0.,
               y[:,None,None]+h[:,None,None]*np.linspace(0.,1.,n+1)[None,:,None])
        quads=np.array(grid(n+1,2,False),int)
        faces=quads[None]+np.arange(len(x))[:,None,None]*(2*n+2)
        ob=geom("Slip",vs,faces.reshape(-1,4).tolist(),stock,recalc=False)
        if not depth:thick(ob,.00103)
        self.meshes.append((ob,vs.reshape(-1,3),depth))
    def pose(self,i,u):
        m=self.path[i-1]
        self.top.matrix_world=Matrix(m.tolist())
        z=m[2,3]
        t=(i-1)*.04
        run=ease(u,.146,.452)
        printed=.166+1.517*run
        def drape(x,v,bias):
            released=np.minimum(printed,v)
            down=np.minimum(released,z-.035)
            excess=released-down
            b=excess/.054
            c=np.minimum(pi/2,b)
            # Hold the first 10 cm rigid against the two pads. Motion from
            # the wrist is already accounted for by the parent matrix.
            free=np.clip((down-.10)/.13,0.,1.)
            sway=down**1.147*free*free*(3.-2.*free)
            across=x+.041*sway*np.cos(7.19*t-6.71*down)*(.558+.46*(1.-run))
            drift=(.024*sway*np.sin(11.31*down-6.1*t)-.054*(1-np.cos(c))
                   -np.maximum(0.,excess-.08482)-bias)
            vertical=-down-.033*np.sin(c)
            # Fade out the vertical component of the wrist tilt at the floor.
            settle=np.clip((.236-(vertical+z))/.192,0.,1.)
            correction=(vertical*(1.-m[2,2])-drift*m[2,1]-across*m[2,0])/m[2,2]
            return vec(across,drift,vertical+settle*settle*(3.-2.*settle)*correction)
        for ob,coords,depth in self.meshes:
            d=coords[:,2]
            live=d<printed
            x=coords[:,0]*np.where(live if depth else True,1.,.00001)
            co=drape(x,d,depth)
            setco(ob.data.vertices,co)
            ob.data.update()
            ob.parent=self.top
        self.root.parent=self.top
        self.root.location=drape(0.,printed,0.)+[0.,.027,.021]
        self.root.rotation_euler.x=printed*27.9
        self.root.scale=(1.,max(.001,1.-run**5),max(.001,1.-run**5))


class Register:
    def __init__(self,shot,w,preview=False):
        s=self.s=load('28d')
        s.frame_end=LENGTH[shot]
        release_cameras(s)
        self.old=set(s.objects)
        self.cam=camera(s,'Who gets the bill')
        self.players=Troupe(s,w,preview)
        self.actors=self.players.actors
        for actor in ['Lead','Host','Junior','Bob','Pony']:
            t=till(w,actor)
            self.players.add(t,detail=.821 if actor in ('Lead','Host') else .531)
            if actor=='Host':cashier=t
        self.new=set(s.objects)-self.old
        self.art=dress(s,self)
        register(s)
        self.slip=Bill(cashier)
        self.hero=self.actors['Lead'].take.world_at('Skull',1)
        s['glow']=.972
        if preview:
            s.render.use_simplify=True
            s.render.simplify_subdivision_render=1
    def goto(self,i,u):
        self.players.pose(i)
        self.art.pose(i,i)
        self.slip.pose(i,u)
        if i<=37:
            p=self.slip.path[i-1,:3,3]
            point_camera(self.cam,(-.635,-1.571,1.579),(-1.248,.509,1.372),57.12,6.1,p)
        else:
            point_camera(self.cam,(-.237,-4.611,1.221),(-.17,.315,1.025),33.24,8.71,(-.324,.267,1.266))
    def close(self):self.players.close()
