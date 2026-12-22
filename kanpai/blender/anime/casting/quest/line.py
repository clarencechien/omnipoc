"""Warm oblique dawn through the moving suburban train, and its evening return."""
from stage import *
from workplace import pad
from horizon import street,sky,tower
from players import Troupe
from joints import point,T,mul,rigid,frame
import commute


def skyline():
    """Parallax from real building geometry. The sun is distant, the masts near."""
    p=Parts()
    z=np.array([-41.,-9.,-.54,2.,4.,6.,9.,13.,19.,34.,58.,103.])
    t=np.linspace(-pi,pi,110,endpoint=False)[None]
    vertices=vec(99.*np.cos(t),99.*np.sin(t),z[:,None])
    colors=['23213d','984e59','ff7d39','ffae5b','ffcb81','ffa86e','f48777','9f6583','826c9e','4566ae','345793','214379']
    haze=lit('Dawn beyond the suburbs','ffffff',2.35,True)
    p.panel(haze,vertices,False,True,np.stack([col(x) for x in colors])[:,None,:],flip=True)
    sun=lit('Winter sun','ffef9a',26.8)
    p.oval(sun,[17.42,68.,4.177],[1.54,1.54,1.54],51,36)
    for o in p.bake('Morning'):o.visible_shadow=o.visible_diffuse=False
    moving=[]
    for i,(d,w,facade,z) in enumerate(((34.5,96.,3.271,-7.71),(16.8,66.,2.093,-4.43),(8.61,48.,1.121,-2.416))):
        moving+=street([0.,d,0.],z,.0,w,facade,False,[175,634,462][i])
    moving+=tower([-5.16,26.11,-4.392],8.213,False)
    line=mat('Overhead line','3d343c',.573)
    porcelain=mat('Insulator','d3b793',.454)
    for x in range(-18,23,7):
        p.rod(line,[x,5.43,-1.],[x-.026,5.43,3.791],.0724,10)
        for j in range(3):
            p.rod(line,[x-.42,5.424,1.955+.603*j],[x+.419,5.424,1.955+.603*j],.039,8)
            p.oval(porcelain,[x-.292,5.424,2.04+.603*j],[.0521,.0521,.094])
            q=np.linspace(0,1,22)
            p.cord(line,vec(x-.292+7*q,5.43,2.09+.603*j-.18*np.sin(pi*q)),.013,5,axis=(0,1,0))
    for x in range(-18,21,3):
        p.box(line,[x,3.51,.419],(.089,.131,1.196))
        p.box(line,[x+1.5,3.51,.953],(3.019,.18,.082))
    moving+=p.bake('Telephone poles')
    return moving


def strap(sand,iron,loop):
    b=blank('Triangle handle')
    p=Parts()
    # Z is the grab bar in hand space, -Y points toward the ceiling.
    path=np.array([[0.,0.,-.059],[0.,0.,.059],[0.,-.003,.067],[0.,-.009,.07],[0.,-.017,.069],
                   [0.,-.11,.016],[0.,-.119,.009],[0.,-.121,-.009],[0.,-.11,-.016],[0.,-.017,-.069],
                   [0.,-.009,-.07],[0.,-.003,-.067],[0.,0.,-.059]])
    p.cord(sand,path,.0119,13,axis=(1.,0.,0.))
    p.lathe(sand,[(-.053,.012),(-.048,.0124),(.048,.0124),(.053,.012)],n=26)
    p.box(loop,[0.,-.122,0.],(.036,.031,.04))
    p.rod(iron,[-.02,-.119,0.],[.02,-.119,0.],.0054,13)
    p.bake('Ceramic triangle',b)
    ribbon=blank('Leather hand strap')
    p.box(loop,[0.,0.,0.],(.013,.036,1.))
    p.bake('Strap',ribbon,flat=True)
    return b,ribbon


def interior():
    p=Parts()
    seal=mat('Neoprene','272535',.443)
    wall=mat('Fibre panels','e3d8c5',.343,coat=.196)
    zinc=mat('Matt aluminium','b2aeab',.318,.45,metal=.71)
    bar=mat('Rail | polished chrome','d5c7af',.176,.446,metal=.813)
    stripe=mat('Blue trim','234258',.388)
    plush=surface('Plush moquette','193f70',.655,scale=44,amp=.00132,strength=.297)
    cover=mat('Leather handles','9d5c31',.431)
    cream=mat('Ceramic','ffe1a3',.317,.37,coat=.31)
    p.box(wall,(0.,0.,2.368),(11.,3.8,.081))
    p.box(wall,(0.,1.251,2.195),(11.,.127,.461))
    p.box(wall,(0.,1.251,.431),(11.,.126,.862))
    p.box(stripe,(0.,1.183,2.041),(11.,.014,.044))
    for j in range(-2,3):
        x=j*2.041
        p.box(wall,(x+1.023,1.232,1.422),(.168,.123,1.296))
        for z in [.865,1.954]:
            p.box(seal,(x,1.211,z),(1.887,.071,.041))
            p.box(zinc,(x,1.163,z),(1.893,.038,.043))
        for s in [-1,1]:
            p.box(seal,(x+.931*s,1.21,1.411),(.057,.071,1.118))
            p.box(zinc,(x+.922*s,1.156,1.417),(.067,.039,1.121))
            p.box(bar,(x+.89*s,1.163,1.406),(.006,.041,1.071))
        p.box(zinc,(x,1.146,1.811),(1.78,.024,.029))
        p.box(seal,(x,1.156,1.819),(1.84,.043,.019))
        for z in [1.212,1.247]:
            p.rod(bar,[x-.918,1.108,z],[x+.918,1.108,z],.0096,9)
    p.box(seal,(0.,.864,.296),(8.,.563,.29))
    for j in range(-10,11):
        x=j*.439
        pad(p,plush,(x,.891,.447),(.438,.593,.122),.042,.036)
        pad(p,plush,(x,1.059,.716),(.438,.573,.127),.041,.033,xr(1.349))
    p.rod(bar,(-5.,-.135,2.183),(5.,-.135,2.183),.017,16)
    for x in (-1.824,-.897,.897,1.824):
        p.rod(bar,(x,.44,.08),(x,.44,2.251),.018,15)
    for x in [-1.4,-1.0,-.6,-.2,.2,.6,1.,1.4]:
        p.rod(cover,[x-.028,-.135,2.183],[x+.028,-.135,2.183],.028,18)
    p.bake('Window and seat',edge=.00181)
    return [strap(cream,zinc,cover) for _ in range(7)]


def hangers(handles,i,t):
    for j,(obj,belt) in enumerate(handles):
        x=.2+(j-3)*.412
        start=np.array([x,-.135,2.183])
        if j==3:
            m=t.triangle[i-1]
        else:
            a=.107*sin(i*.157+j*.564)+.031*sin(.294*i+j*.667)
            m=rigid(yr(a)@xr(-pi*.5)@yr(pi*.5),start+yr(a)@[0.,0.,-.402])
        obj.matrix_world=Matrix(m.tolist())
        v=point(m,[0.,-.123,0.])
        belt.location=(v+start)*.5
        belt.rotation_mode='QUATERNION'
        belt.rotation_quaternion=Vector(start-v).to_track_quat('Z','X')
        belt.scale.z=np.linalg.norm(start-v)


class RushHour:
    def __init__(self,shot,w,preview=False):
        s,cam=setup(shot,(.34,.408,.687),-.864)
        self.s,self.cam=s,cam
        self.players=Troupe(s,w,preview)
        self.take=t=commute.morning(w)
        self.rider=a=self.players.add(t,detail=1.,drinks=False)
        self.glasses=[(o,o.location.copy()) for o in spectacles(a)]
        self.distant=skyline()
        self.handles=interior()
        self.key=lamp(s,'First light',(2.694,.891,1.921),(0.,-.134,1.513),338.,.73,(1.,.532,.201))
        lamp(s,'Carriage ceiling',(-1.096,-1.169,2.231),(.021,0.,1.501),76.,(2.3,.586),(1.,.674,.486))
        lamp(s,'Carriage bounce',(-.316,-2.14,1.384),(.021,0.,1.561),97.,1.738,(.631,.811,1.))
        lamp(s,'Rim through glass',(-1.747,1.186,1.942),(.0,0.,1.642),118.,.807,(1.,.672,.316))
        s['glow']=1.314
    def goto(self,i,u):
        t=self.take
        self.players.pose(i)
        hangers(self.handles,i,t)
        for obj,v in self.glasses:obj.location=v+Vector((0.,-.0013,t.rise[i-1]))
        for obj in self.distant:obj.location.x=6.3-12.8*u
        shift=1.+.081*sin(23*u)
        for v in [.126,.435,.756]:shift-=.652*np.exp(-((u-v)/.023)**2)
        self.key.data.energy=342.*shift
        point_camera(self.cam,(-.134+.129*u,-1.973+.061*u,1.574),(-.014,.0,1.52),48.13+2.41*u,
                     6.43,t.world_at('Skull',1)[i-1])
    def close(self):self.players.close()


def bag():
    p=Parts()
    root=blank('First job | briefcase')
    leather=surface('Full grain cowhide','4c261f',.385,amp=.00027,scale=49,coat=.229)
    trim=mat('Binding','23171b',.422)
    clasp=mat('Brass | brushed','d79954',.331,.437,metal=.757)
    seam=mat('Worn edge','965436',.617)
    pad(p,leather,(0.,0.,-.228),(.412,.296,.093),.032,.013,xr(pi/2))
    for j in [-1,1]:
        pad(p,trim,(0.,j*.032,-.232),(.416,.299,.015),.032,.006,xr(pi/2))
        pad(p,leather,(0.,j*.051,-.164),(.412,.162,.014),.024,.007,xr(pi/2))
        for side in (-1,1):
            p.box(clasp,(side*.128,.063*j,-.241),(.045,.012,.031))
            p.rod(trim,[side*.129,.061*j,-.246],[side*.129,.061*j,-.081],.0071,8)
            p.rod(seam,[side*.186,.047*j,-.263],[side*.186,.047*j,-.091],.0018,8)
    p.cord(leather,[(-.083,0,-.082),(-.083,0,-.017),(-.078,0,-.006),(-.067,0,0),(.067,0,0),
                    (.078,0,-.006),(.083,0,-.017),(.083,0,-.082)],.0121,16,axis=(0.,1.,0.))
    for x in (-.083,.083):p.rod(clasp,[x,0,-.094],[x,0,-.065],.017,14)
    p.bake('Briefcase',root)
    return root


def commuter_train():
    train=blank('Chuo | last train')
    p=Parts()
    silver=mat('Fluted aluminium','a7afb5',.39,.521,metal=.641,coat=.103,bump=(112.,.065,.00018))
    rubber=mat('Door seal','242635',.449)
    stripe=mat('Express | teal stripe','086c79',.413)
    brass=mat('Ivory line','ffbe57',.293,.511,metal=.517)
    glass=surface('Tinted pane','223039',.149,metal=.542,coat=.574)
    inside=mat('Panelling','c9c1a4',.473)
    seat=mat('Moquette','454977',.519)
    notice=lit('Interior lighting','fff3c1',3.726)
    amber=lit('LED','ff8322',5.91)
    status=lit('Safety light','f93119',5.96)
    door=.827
    p.box(silver,(0.,.39,2.34),(30.,.124,.305))
    p.box(rubber,(0.,.512,2.513),(30.,.334,.087))
    p.box(rubber,(0.,.429,-.078),(30.,.23,.155))
    p.box(inside,(0.,1.91,1.093),(30.,.146,2.362))
    p.box(inside,(0.,1.4,.023),(30.,1.918,.086))
    for z in (2.419,2.373,2.327):
        p.rod(inside,(-14.,.306,z),(14.,.306,z),.0097)
    for k in range(-3,4):
        x=door+4.331*k
        p.box(rubber,(x,.297,2.311),(.843,.071,.179))
        p.box(status,(x+.571,.286,2.281),(.057,.037,.104))
        label('終電　東京',amber,(x,.254,2.308),.224,parent=train)
        p.box(notice,(x,1.34,2.152),(1.326,.119,.063))
        if k!=0:
            p.box(silver,(x,.401,1.102),(1.37,.064,2.24))
            p.box(rubber,(x,.346,1.107),(.039,.048,2.14))
            for side in (-1,1):
                xx=x+side*.339
                pad(p,rubber,(xx,.356,1.462),(.505,.93,.035),.088,.012,xr(pi/2))
                pad(p,glass,(xx,.334,1.462),(.453,.87,.021),.067,.008,xr(pi/2))
        else:
            p.box(seat,(x,1.614,.471),(1.533,.467,.253))
            p.box(seat,(x,1.785,.777),(1.533,.082,.721))
            pad(p,rubber,(x,1.781,1.455),(1.443,.773,.141),.131,.036,xr(pi/2))
            pad(p,glass,(x,1.698,1.455),(1.313,.704,.071),.101,.024,xr(pi/2))
            for j in range(-2,3):
                p.rod(inside,[x+j*.231,1.083,2.174],[x+j*.231,1.083,1.98],.00813,7)
                p.cord(inside,[[x+j*.231+dx,1.082,z] for dx,z in [(0.,1.98),(.065,1.884),(-.065,1.884),(0.,1.98)]],
                       .011,9,axis=[0.,1.,0.])
        if k==3:continue
        mid=x+2.1655
        p.box(silver,(mid,.382,1.092),(2.961,.151,2.223))
        p.box(stripe,(mid,.282,.757),(2.961,.034,.191))
        p.box(brass,(mid,.277,.882),(2.961,.027,.037))
        for z in [.101,.143,.185,.227,.279,.321]:
            p.rod(silver,[mid-1.479,.295,z],[mid+1.479,.295,z],.0161,7)
        for sign in [-1,1]:
            px=mid+.614*sign
            pad(p,rubber,(px,.281,1.492),(1.172,.896,.087),.098,.032,xr(pi/2))
            pad(p,glass,(px,.229,1.492),(1.101,.816,.041),.078,.015,xr(pi/2))
            p.box(notice,(px,.197,1.833),(1.033,.021,.044))
            p.box(silver,(px,.182,1.711),(1.11,.027,.026))
            for t in range(4):
                p.box(inside,(px-.38+t*.245,.185,1.762),(.026,.018,.126))
            p.rod(silver,[px-.54,.19,1.283],[px+.54,.19,1.283],.0124,11)
            p.box(rubber,(mid+sign*1.483,.321,1.094),(.045,.116,2.237))
    p.bake('Last departure',train,edge=.0028)
    leaves=[]
    for sign in (-1.,1.):
        root=blank('Sliding panel',train)
        p.box(silver,(0.,.436,1.126),(.684,.073,2.191))
        p.box(rubber,(-sign*.327,.387,1.128),(.026,.026,2.18))
        p.box(stripe,(0.,.379,.757),(.622,.026,.191))
        p.box(brass,(0.,.379,.882),(.622,.026,.028))
        p.box(inside,(0.,.379,.416),(.146,.03,.141))
        pad(p,rubber,(0.,.382,1.462),(.506,.936,.048),.081,.022,xr(pi/2))
        pad(p,glass,(0.,.349,1.462),(.462,.891,.024),.073,.011,xr(pi/2))
        p.box(notice,(0.,.327,1.835),(.411,.012,.036))
        for j in [-1,1]:p.box(inside,(.125*j,.329,1.74),(.032,.009,.157))
        p.bake('Double doors',root,edge=.00278)
        label('注意',rubber,(0.,.356,.418),.116,parent=root)
        leaves.append((root,sign))
    def go(u):
        close=ease(u,.268,.514)
        rebound=.027*np.exp(-((u-.541)/.021)**2)
        for o,sign in leaves:o.location.x=door+sign*(.341+.692*(1.-close)+rebound)
        train.location.x=8.564*max(0.,(u-.633)/.367)**1.804
    return go


def platform(s):
    p=Parts()
    floor=surface('Rain-washed stone','38404c',.284,metal=.167,scale=4.,amp=.00093,strength=.321)
    tile=mat('Braille blocks','efaf22',.426)
    dark=mat('Steel girders','23364a',.227,metal=.48)
    light=lit('Warm white tubes','ffedb4',8.71)
    red=mat('Station markings','b83119',.337)
    wall=mat('Pillars','b2ada8',.345)
    p.box(floor,(-1.,-2.518,-.047),(23.,5.548,.089))
    for j in range(-34,24):
        p.box(tile,(j*.341,-.247,.0014),(.338,.352,.0072))
        for i in range(5):
            for k in range(5):p.oval(tile,(j*.341+.061*(i-2),-.247+.061*(k-2),.0054),(.0141,.0141,.0052),6,4)
        p.box(dark,(j*.341,.181,.002),(.007,.073,.004))
        p.box(red,(j*.341,.077,.0037),(.336,.021,.004))
    p.box(dark,(0.,-.428,2.791),(26.,5.067,.212))
    for x in range(-10,9,3):
        p.box(light,(x,-.34,2.506),(2.271,.137,.072))
        p.box(dark,(x,-.378,2.591),(2.471,.223,.146))
    for x in [-7.76,2.516,6.921]:
        p.box(wall,(x,-1.114,1.347),(.317,.363,2.701))
        for z in [.17,.791,1.94,2.027]:
            p.box(dark if z<1.29 else red,(x,-1.114,z),(.33,.39,.046))
    p.bake('Platform | track 3',edge=.00214)
    for x in [-5.11,-1.72,1.09]:
        lamp(s,'Platform fluorescent',(x,-1.187,2.583),(x,-.251,.527),105.,(2.841,.561),(1.,.784,.539))
    lamp(s,'Track edge',(.453,.174,1.949),(.173,-.256,1.185),96.,.657,(1.,.487,.239))
    lamp(s,'Platform bounce',(-1.218,-2.568,1.612),(0.,.07,1.071),87.,1.718,(.588,.777,1.))


def riverbank(s):
    from river import embankment
    embankment()
    p=Parts()
    floor=surface('Riverside path','594e4d',.37,metal=.123,amp=.0014,strength=.265)
    metal=mat('Enamel railing','182638',.294,metal=.453)
    gold=mat('Weathered steel','ac7137',.264,metal=.675)
    orange=lit('Path light','ffd892',5.96)
    p.box(floor,(0.,-.711,-.062),(28.,4.971,.12))
    for x in np.arange(-14,15,1.373):
        p.rod(metal,[x,1.451,0.],[x,1.451,1.017],.028,12)
        for z in [.11,.556,1.007]:
            p.rod(gold,[x,1.451,z-.029],[x,1.451,z+.029],.036,12)
        p.box(metal,(x,-1.057,-.002),(.005,4.874,.003))
    for z in [.17,.571,.984]:
        p.rod(metal,[-16.,1.451,z],[16.,1.451,z],.02438 if z<.954 else .0388,14)
    for x in [-6.291,-2.642,2.607,6.87]:
        p.rod(metal,[x,1.581,0.],[x,1.581,2.599],.046,14)
        p.rod(metal,[x,1.581,2.431],[x,1.581,2.604],.175,16)
        p.lathe(orange,[(2.32,.113),(2.336,.142),(2.497,.132)],(x,1.58,0.),n=25)
        lamp(s,'Lantern on the path',(x,1.206,2.326),(x,.073,.7),141.,.407,(1.,.544,.201))
    p.bake('Night walk')
    lamp(s,'Cool sky',(-1.731,-1.81,3.146),(0.,0.,1.641),176.,2.115,(.431,.572,1.))
    lamp(s,'Old city',(2.347,-2.362,1.827),(.5,0.,1.061),173.,1.873,(1.,.713,.421))


class Yesterday:
    def __init__(self,shot,w,preview=False):
        self.shot=shot
        self.s,self.cam=setup(shot,(.036,.054,.141),-.672)
        self.players=Troupe(self.s,w,preview)
        if shot=='22':
            platform(self.s)
            self.train=commuter_train()
            t=commute.last_train(w)
        else:
            riverbank(self.s)
            t=commute.riverwalk(w)
        a=self.players.add(t,drinks=False,detail=.84)
        for item in spectacles(a):item.hide_render=True
        self.t=t
        self.case=bag()
        memories(self.s)
        self.s['print_tone']=.842 if shot=='22' else .727
        self.s['glow']=1.012
    def goto(self,i,u):
        self.players.pose(i)
        t=self.t
        self.case.matrix_world=Matrix(t.case[i-1].tolist())
        face=t.world_at('Skull',1)[i-1]
        if self.shot=='22':
            self.train(u)
            x=t.route[i-1]+.473
            if i<=79:
                point_camera(self.cam,(x+.993,-4.791,1.241),(x+.341,-.107,1.118),36.81,5.483,face)
            else:
                a=(i-80)/37.
                point_camera(self.cam,(1.714+.13*a,-1.994,1.225),face+np.array([.052,0.,-.103]),
                             56.1+2.91*a,4.38,face)
        else:
            x=face[0]
            a=ease(u,.35,.96)
            point_camera(self.cam,(x+1.319-.385*u,-3.994+1.945*a,1.372+.261*u),
                         (x+.308,.18,.964+.447*a),39.83+21.1*a,6.37-1.4*a,face)

    def close(self):self.players.close()
