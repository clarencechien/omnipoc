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
