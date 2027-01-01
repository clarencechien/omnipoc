"""A lantern assistant with a pleated shade, expression lights and two articulated arms."""
from stage import *
from workplace import Desk,studio,pad,plant,windows
from gestures import delegate
from joints import point,rigid,mul,frame,triangle,T,lowpass
from players import Troupe,track,blink,deg,sweep,pulse,ortho,cross


def pose_between(obj,p,q):
    v=Vector(q)-Vector(p)
    obj.location=p
    obj.rotation_quaternion=v.to_track_quat('Z','Y')
    obj.scale.z=v.length


def closing(index,jaw):
    return (2*index-1)*(.00179+.007*jaw)


class Lantern:
    def __init__(self,s):
        self.s=s
        self.r=blank('灯 | lantern')
        dark=surface('Black lacquer','231318',.229,coat=.394,scale=16)
        mica=mat('Lustrous face','130e18',.326,.297,coat=.39,metal=.239)
        bronze=surface('Bronze ribs','a95424',.316,metal=.726,coat=.218)
        nylon=mat('Tassel','c22715',.47,sheen=.634)
        self.skin=mat('Mulberry paper','ffd5a2',.534,.243,sss=.068,emit=1.86,bump=(107,.43,.00031))
        for m in [self.skin]:m.cycles.emission_sampling='NONE'
        bamboo=mat('Woven bamboo','733415',.463)
        ice=lit('Light panel','47fdff',6.1)
        rouge=lit('Cheeks','ff4246',.946)
        p=Parts()
        z=np.linspace(-.138,.138,121)
        profile=.131*np.sqrt(1-(z/.167)**2)*(1.-.012*np.cos(tau*z/.017))
        p.lathe(self.skin,np.stack((z,profile),1),n=82)
        for h in np.arange(-8,9)*.017:
            r=.131*sqrt(1-(h/.167)**2)
            p.ring(bamboo,(0.,0.,h),r,.00136,72,6)
        for sign in [-1,1]:
            p.lathe(dark,[(sign*.134,.076),(sign*.139,.081),(sign*.143,.081),(sign*.146,.075),
                         (sign*.165,.073),(sign*.168,.071),(sign*.168,.033)])
            for h,r in ((.143,.081),(.164,.073)):p.ring(bronze,[0.,0.,h*sign],r,.0018,68,7)
        pad(p,mica,(0.,-.115,.004),(.187,.115,.053),.056,.023,xr(pi/2))
        for sign in [-1,1]:
            p.oval(rouge,(sign*.065,-.1414,-.014),(.009,.003,.005))
            p.oval(bronze,(sign*.127,0.,-.029),(.019,.018,.018))
        a=np.linspace(-1.,1.,21)
        p.cord(ice,vec(a*.013,-.143,.0091*a*a-.021),.00219,9,axis=(0,1.,0))
        p.bake('Chōchin | face',self.r)
        self.eyes=[]
        for sign in [-1,1]:
            p=Parts()
            p.oval(ice,(0.,0.,0.),(.011,.004,.026),28,17)
            eye=p.bake('Blink',self.r)[0]
            eye.location=(sign*.036,-.142,.009)
            self.eyes.append(eye)
        p=Parts()
        self.twine=blank('Hemp cord',self.r,(0.,0.,-.163))
        p.lathe(bronze,[(-.024,.008),(-.004,.009)])
        p.lathe(nylon,[(-.095,.012),(-.084,.011),(-.036,.008),(-.022,.011)])
        for j in range(33):
            ray=vec(cos(j*2.4),sin(j*2.4),0.)
            p.rod(nylon,ray*.011+[0.,0.,-.084],ray*.013+[0.,0.,-.102-.005*sin(j)],.00126,5)
        p.bake('Tassel',self.twine)
        self.arms={}
        for sign in (-1,1):
            objs=[]
            for k in range(2):
                p=Parts()
                p.lathe(mica,[(0,.012),(.041,.014),(.912,.013),(1,.009)],n=17)
                for z in (.129,.815):p.lathe(bronze,[(z,.014),(z+.046,.014)])
                link=blank('Servo')
                link.rotation_mode='QUATERNION'
                p.bake('Spindle',link)
                objs.append(link)
            p=Parts()
            p.oval(dark,(0.,0.,0.),(.017,.016,.016),18,12)
            elbow=p.bake('Elbow')[0]
            end=blank('Pincer')
            p=Parts()
            p.oval(bronze,(0.,.001,.018),(.016,.013,.013))
            p.bake('Coupler',end)
            pads=[]
            for k in (-1,1):
                p=Parts()
                p.cord(mica,[[0.,k*.001,.022],[0.,k*.009,.015],[0.,k*.004,.003],[0.,k*.002,-.003]],.0041,9,axis=(1,0,0))
                pads.append(p.bake('Pincer tips',end)[0])
            self.arms[sign]=objs+[elbow,end,pads]
        self.light=dot(s,'Floating warm light',(0.,0.,1.),3.1,.12,(1.,.469,.136))
        self.bulb=next(o for o in s.objects if o.data==self.light)

    def place(self,pos,heading,pitch,roll,shut,t,grab=None,jaw=.7,salute=0.):
        R=zr(heading)@xr(pitch)@yr(roll)
        self.r.matrix_world=Matrix(rigid(R,pos).tolist())
        self.twine.rotation_euler=(.14*cos(t*3.1),.248*sin(t*4.29)+.141*cos(t*7),.08*sin(t*6))
        self.bulb.location=pos+R@[0.,-.11,-.103]
        em(self.skin,1.64+.31*sin(t*3.73)+.66*salute)
        for eye in self.eyes:
            eye.scale.z=max(.088,1.-shut)
            eye.scale.x=1.+.33*shut
        for sign in (-1,1):
            top,low,elbow,pin,pads=self.arms[sign]
            root=pos+R@[sign*.126,0.,-.029]
            if sign<0 and grab is not None:
                end=grab[:3,3]
                r=grab[:3,:3]
            else:
                up=salute if sign==1 else 0.
                end=pos+R@lerp([sign*(.212+.024*sin(t*4.)), -.041,-.118+.018*cos(4*t)],
                              [sign*.118,-.076,.077],up)
                r=R@yr(sign*(-.49-2.38*up))
            wrist=end+r@[0.,0.,.019]
            mid,q=triangle(root,wrist,.092,.102,R@[sign*.41,-.33,-.61],straight=.993)
            if np.linalg.norm(wrist-q)>.006:mid=(wrist+root)*.5+R@[0.,-.008,-.019]
            pose_between(top,root,mid)
            pose_between(low,mid,wrist)
            elbow.location=mid
            pin.matrix_world=Matrix(rigid(r,end).tolist())
            for index,pad0 in enumerate(pads):
                pad0.location.y=closing(index,jaw if sign<0 else .588)


def laptop(at,yaw):
    p=Parts()
    titanium=surface('Anodized shell','727686',.312,.524,.172,scale=61)
    dark=mat('Keys','242232',.391)
    ink=lit('Panel','87baf2',1.82)
    root=blank('Notebook',loc=at)
    root.rotation_euler.z=yaw
    pad(p,titanium,(0.,0.,.006),(.322,.233,.012),.009,.004)
    for r in range(5):
        for j in range(13):pad(p,dark,((j-6)*.021,.009-r*.021,.013),(.0183,.0183,.003),.003,.00082)
    pad(p,dark,(0.,.067,.012),(.107,.064,.0018))
    p.local((0.,-.111,.009),xr(.347))
    pad(p,titanium,(0.,0.,.111),(.322,.224,.008),.011,.002,xr(pi/2))
    p.box(ink,(0.,.0046,.111),(.299,.00039,.203))
    p.bake('Present day | notebook',root)


def handoff(t):
    u=t.u
    lift=sweep(u,.411,.694)
    celebrate=pulse(u,.68,.799,.889,1.06)
    bob=.021*np.sin(19.84*u)+.016*np.cos(11*u)
    pos=vec(.513-.13*pulse(u,.134,.415,.554,.789),-.143-.056*pulse(u,.164,.368,.677,.916),
            1.361+bob-.064*pulse(u,.227,.411,.52,.66)+.064*celebrate)
    near=sweep(u,.271,.444)
    release=sweep(u,.481,.631)
    n=np.argmin(abs(u-.503))
    carry=t.card.copy()
    # The sheet remains in the actor's fingers through the first grip. Then
    # its outer edge moves with the assistant and the lead's hand pulls back.
    carry[n:]=t.card[n]
    pivot=vec(.121,0.,.024)
    end=pos+vec(-.211,-.13,-.129+.013*np.sin(12*u))
    rot=zr(-.186-.158*np.sin(10*u))@yr(-.263+.101*np.sin(16*u))@xr(-.14)
    fixed=rigid(rot,end-mul(rot,pivot))
    move=sweep(u,.51,.73)
    card=rigid(ortho(cross(carry[:,:3,:3],fixed[:,:3,:3],move)),cross(carry[:,:3,3],fixed[:,:3,3],move))
    touch=point(card,pivot)
    idle=pos+vec(-.214,-.097,-.128+.041*np.sin(17*u))
    pin=rigid(card[:,:3,:3],cross(idle,touch,near))
    if hasattr(t,'transfer'):card,pin=t.transfer(card,pin)
    return pos,card,pin


def task_grip(t,u):
    return 1.-ease(u,.384,.475)+getattr(t,"claw_allowance",0.)/.007


def request_card():
    p=Parts()
    note=mat('Request | ochre','ffc849',.628)
    ink=mat('Request | ink','42251e',.553)
    memo=blank('Request')
    pad(p,note,(.057,0.,0.),(.153,.089,.0012),.004,.00045,xr(pi/2))
    p.box(ink,(.068,-.0009,-.008),(.087,.0005,.003))
    p.box(ink,(.048,-.0009,-.019),(.047,.0005,.003))
    label('本日の依頼',ink,(.063,-.0012,.012),.037,parent=memo,serif=True)
    p.bake('Task',memo)
    return memo


class Transfer:
    def __init__(self,shot,w,preview):
        self.s,self.cam=studio(True,shot)
        self.s['glow']=1.374
        windows(True,0.,1.451,(.069,0.,0.),pitch=1.19)
        self.players=Troupe(self.s,w,preview)
        self.t=t=delegate(w)
        self.players.add(t)
        self.face=t.world_at('Skull',1)
        self.lamp=Lantern(self.s)
        self.pos,self.card,self.grip=handoff(t)
        self.shut=blink(t.u,.083,.482,.809,.91,width=.033)
        self.salute=pulse(t.u,.579,.763,.819,1.03)
        d=Desk(self.s,True)
        d.table((0.,-.563,0.),2.69,.717)
        d.chair((-.403,.138,0.),radians(52))
        d.still_life()
        laptop((.126,-.535,.741),radians(39))
        plant((-.919,.914,.63),2.114,819)
        plant((1.238,.811,.633),1.816,320)
        shelf=Parts()
        shelf.box(d.birch,(0.,.981,.594),(5.13,.738,.069))
        for j in range(23):
            x=(j-11)*.158
            h=.249+.066*sin(.51*j)
            shelf.box(d.denim if j%3 else d.dark,(x,.974,.63+.5*h),(.11,.231,h))
            shelf.box(d.paper,(x,.852,.67+.5*h),(.064,.007,.117))
            shelf.box(d.brass,(x,.851,.651),(.045,.004,.021))
        shelf.bake('Accounting',edge=.0023)
        self.memo=request_card()
        lamp(self.s,'Soft key',(.757,-.886,1.95),(-.246,-.039,1.245),48,.769,(1.,.766,.511))
        lamp(self.s,'Lift',(-1.31,-.687,1.671),(-.287,-.077,1.104),18,.779,(1.,.549,.172))
        lamp(self.s,'Fluorescent',(-.713,.617,1.687),(-.413,-.078,1.312),43,(.247,.678),(.454,.683,1.))
        lamp(self.s,'City spill',(1.234,.195,1.68),(.11,.883,1.123),9,.711,(.318,.551,1.))

    def goto(self,i,u):
        k=i-1
        self.players.pose(i)
        self.memo.matrix_world=Matrix(self.card[k].tolist())
        self.lamp.place(self.pos[k],-.59+.33*ease(u,.516,.777),
                        .08+.08*sin(u*16.813),-.073*cos(u*17.4)-.21*self.salute[k],
                        self.shut[k],self.t.t[k],self.grip[k],task_grip(self.t,u),self.salute[k])
        if i<40 or i>=67:
            point_camera(self.cam,lerp([-.169,-2.061,1.37],[.097,-1.988,1.43],u),
                         [.079,-.092,1.136+.058*u],40.67+u*1.64,4.38,lerp(self.face[k],self.pos[k],ease(u,.289,.804)))
        else:
            a=(i-40)/26.
            point_camera(self.cam,lerp([.419,-1.147,1.315],[.195,-1.063,1.27],a),[.169,-.271,1.162],
                         69+4*a,4.922,self.card[k,:3,3]+[.037,0.,0.])

    def close(self):self.players.close()
