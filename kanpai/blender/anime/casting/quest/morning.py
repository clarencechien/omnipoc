"""Porcelain, woven cotton and the bathroom mirror."""
from stage import *
from players import Troupe
from vanity import silver
from joints import mul,point


def cotton(a):
    """Crew neck with bound ribbing, cut to the original armhole notches.

    Both half-fronts close at the centre. Keep the original 97x98 panel UVs
    for drape and the cuff return, with no tailoring hardware or lapels.
    """
    from suitroom import neckline
    from needle import section,rows,cloth,piping,facing,ribbing
    from trousers import dress_bottom
    from tailor import Tailor
    neckline(a)
    cut=Tailor(a)
    stock=cloth('Washed cotton','f4e7d3','jersey')
    rib=cloth('Rib edging','e2d1bb','jersey')
    edging=cloth('Top-stitching','fbf6eb','shirt')
    cut.suit=cut.shirt=cut.roll=stock
    cut.white=cut.lining=cut.thread=rib
    collars=[]
    for sign,tag in [(-1,'.R'),(1,'.L')]:
        theta=np.linspace(0.,pi,98)[None,:]
        co=np.cos(theta)
        sn=np.sin(theta)
        v=cut.base+(cut.end-cut.base)*rows(97)**1.073
        arc=(.5+.5*co)**1.9
        gap=13.7+19.94*arc
        v=v+gap*(1.-smooth((v-cut.base)/65.2))
        w,front,back,_=cut.block(v)
        fold=np.cos(11*theta+sign*.44+.047*v)*np.sin(4.171*theta+.031*v)*smooth((v-277.)/85)
        w=w*(.972+.061*smooth((v-342)/67.))+fold*1.87
        q=section(theta,v,w,front+.72*fold,back-.95*fold,.79)
        q[...,0]*=sign
        q[...,0]-=.318*sign*smooth((co-.984)/.016)
        q[...,2]+=1.84*np.sin(12.78*theta+.032*v)*smooth((v-396)/101.)*sn
        facing(a,'Coat forepart'+tag,q,stock,a.torso,1,1.76,flip=sign>0,loop=False,sim=True)
        collars.append(q[0])
        piping(a,'Jersey hem',q[-1],.87,rib,a.torso,axis=(0,0,1))
        cut.sleeve(sign)
    q=np.concatenate((collars[0][:0:-1],collars[1][:-1]),axis=0)
    g=rows(15)
    angle_=np.linspace(-pi,pi,len(q),endpoint=False)[None]
    pleat=ribbing(angle_,g,77)
    n=unit(q*[1.,1.,0.])
    edge=q[None]+n[None]*(1.103+.336*pleat-5.13*g)[...,None]+vec(0.,0.,-7.4*g+.6*np.sin(pi*g))
    facing(a,'Rib knit crewneck',edge,rib,a.torso,1,2.18,flip=False)
    for j in (1,3):
        row=edge[j]+n*1.01
        piping(a,'Needle line | rib',np.concatenate([row,row[:1]],axis=0),.293,edging,a.torso,axis=(0,0,1))
    for ob in a.rig.children_recursive:
        if ob.name.startswith('Kissing button'):ob.hide_render=True
    dress_bottom(a)


def bathroom(s):
    p=Parts()
    grout=mat('Grout','b0c4c7',.76)
    tones=['417d91','528a96','488391','3d8190','367987','468490','538996','548996']
    tiles=[surface('Celadon | '+color,color,.254,coat=.43,scale=32,strength=.13,amp=.00023) for color in tones]
    rng=np.random.default_rng(792)
    p.box(grout,[0.,1.64,1.52],[4.47,.077,3.2])
    for j in range(12):
        for k in range(17):
            p.box(tiles[rng.integers(len(tiles))],
                  ((k-8)*.232,1.596-rng.random()*.00131,.154+.232*j),(.2297,.026,.2294))
    p.bake('Glazed mosaic',edge=.0028)
    cream=mat('Biscuit glaze','f6e9ce',.269,.414,coat=.39)
    wood_=wood('Hinoki','ad6736','f1b862',(1.,51.,68.),.384)
    steel=mat('Nickel','c6d0d1',.223,.51,metal=.789)
    garden=mat('Shampoo','2e8875',.19,.531,coat=.41)
    p.box(wood_,(.017,1.419,1.072),(2.284,.269,.061))
    p.box(cream,(.014,1.453,.517),(2.31,.215,1.052))
    for i,(h,r) in enumerate([(.188,.056),(.236,.041),(.127,.066),(.273,.041)]):
        x=.432+.114*i
        p.local((x,1.401,1.104))
        p.lathe(cream if i%2==0 else garden,[(0.,r*.9),(.008,r),(.824*h,r),(.917*h,r*.918),(h,.015)],n=31)
        p.lathe(steel,[(h,.018),(h+.016,.018),(h+.017,.008),(h+.041,.008)],n=21)
        p.box(cream,(.017,0.,h+.044),(.072,.019,.016))
        p.box(cream if i%2 else garden,(0.,-r,h*.448),(r*.971,.003,h*.212))
    p.local()
    p.rod(steel,[-1.147,1.452,1.613],[-.441,1.452,1.613],.0167,24)
    for x in [-1.143,-.446]:
        p.rod(steel,[x,1.462,1.613],[x,1.594,1.613],.021,22)
    p.bake('Details | mirror',edge=.00147)
    towel=surface('Apricot linen','d48d62',.72,scale=87,strength=.57,amp=.00113)
    stripe=mat('Towel stripe','f7e9d5',.593)
    p=Parts()
    for j in [0,1]:
        nx=63
        g=np.linspace(0,1,62)[:,None]
        a=np.linspace(0.,1.,nx)[None]
        pos=vec(-.982+.391*a+g*.013*np.sin(a*16.),
                1.448+(-.026 if j==0 else .018)+(.005+.017*g)*np.sin(34.231*a+g),
                1.631-g*(.557 if j==0 else .42)+.014*np.sin(15.*a)*g)
        ob=geom('Towel',pos,grid(*pos.shape[:2],False,False),towel,sub=1,recalc=False)
        thick(ob,.008,-.5)
        if not j:
            for q in [5,10,12]:p.cord(stripe,pos[-q]+[0.,-.006,0.],.0051,7,axis=(0.,0.,1.))
    p.bake('Linen stripe')
    # Morning sun through a narrow venetian blind. Shadow bars are real
    # occluders so they sweep over the fingers during the pull.
    bamboo=mat('Blind','ffe6bc',.497)
    for i in range(23):
        p.box(bamboo,(-1.229,.47,.412+.14*i),(.067,2.75,.041),yr(-.221))
    p.bake('Blind')
    lamp(s,'First light',(-2.381,-.222,2.694),(-.1,.76,1.486),531.,(.355,.264),(1.,.74,.451))
    lamp(s,'Mirror fill',(.657,-.956,1.681),(-.094,.294,1.518),56.,1.274,(.812,.892,1.))
    lamp(s,'Window wash',(-.663,-.497,1.936),(-.028,.197,1.413),71.,.928,(1.,.813,.612))
    lamp(s,'Skylight',(.604,1.161,2.293),(.053,.316,1.612),171.,.81,(.944,.963,1.))


class WhiteHair:
    def __init__(self,take):
        self.t=take
        self.a=np.linspace(-1.,1.,58)
        self.r=.00121*(1.-.83*abs(self.a)**4)
        thread=lit('Silver thread','fff8df',2.83)
        path=self.shape(0)
        self.mesh=geom('One white hair',path,grid(*path.shape[:2]),thread,sub=1,recalc=False)
        self.mesh.visible_shadow=False

    def shape(self,i):
        t=self.t
        h=t.read[i]
        relax=t.out[i]
        age=t.t[i]
        r=.5+.5*np.cos(9.13*age)
        v=self.a
        base=t.base[i]
        rest=base+np.array([.021,-.017,.058])
        root=lerp(rest,t.tip[i],max(float(t.catch[i]),float(relax)))
        start=lerp(base,root+np.array([-.047+.01*r,.021,-.052]),relax)
        dest=root+np.array([.034-.071*h-.012*r,.019,.073+.005*r])
        ends=np.where((v<=0.)[:,None],start,dest)
        path=root+(ends-root)*abs(v)[:,None]
        path+=vec(-.012*np.sin(v*pi)+.011*v*v*np.sin(v*6.371+age*4.31),
                  -.009*np.sin(v*pi),.006*np.sin(v*4.639))
        if t.catch[i] > 0.:
            # Guide the section trapped between the pads along their common
            # tangent. Let the ends curve away without driving the shaft
            # through the tips when the hand changes orientation.
            T=t.grip_axes[i]
            tangent=T@unit(np.array([.012,-.43,.903]))
            free=root+np.array([.026-.068*h-.011*r,.01,.079+.008*r])
            bottom=lerp(base,root-tangent*.045+np.array([-.022+.006*r,.009,-.011]),relax)
            dv=abs(v)[:,None]
            extension=np.where((v<=0.)[:,None],bottom-root,free-root)
            length=np.where(v<=0.,.052,.087)
            straight=(v*length)[:,None]*tangent
            curve=root+straight+dv**2.6*(extension-np.sign(v)[:,None]*length[:,None]*tangent)
            curve+=np.array([.010,-.006,.002])*(v*v*np.sin(v*pi))[:,None]
            path=lerp(path,curve,smooth(t.catch[i]/.72))
        return tube(path,self.r,8,(0.,1.,0.))
    def goto(self,i):
        setco(self.mesh.data.vertices,self.shape(i))
        self.mesh.data.update()


class Washroom:
    def __init__(self,shot,w,preview=False):
        s,self.cam=setup(shot,(.176,.249,.334),-.914)
        self.s=s
        bathroom(s)
        self.players=Troupe(s,w,preview)
        self.t=silver(w)
        self.players.add(self.t,detail=1.,wardrobe=cotton)
        self.strand=WhiteHair(self.t)
        s['glow']=.936
    def goto(self,i,u):
        self.players.pose(i)
        self.strand.goto(i-1)
        pos=self.t.world_at('Skull',1)[i-1]
        point_camera(self.cam,(-.11,-1.322,1.622),(.0,.162,1.601),54.6,5.76,
                     lerp(pos,self.t.tip[i-1],.574*self.t.read[i-1]))
    def close(self):self.players.close()
