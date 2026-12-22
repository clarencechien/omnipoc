"""Strawberry shortcake, piped Chantilly, individually timed flames and cooling wicks."""
from stage import *
from celebrate import CAKE_POSITION


def cream(p,finish,place,angle,width=.022,height=.038):
    p.local(place,zr(angle))
    z=np.linspace(0,1,22)[:,None]
    a=np.linspace(0,tau,36,endpoint=False)[None,:]
    t=a+z*1.93
    r=width*(1.+.147*np.cos(a*6+.471))*(1.-z**2.38)**1.18*(.848+.164*np.sin(5.85*z+.18))
    p.panel(finish,vec(r*np.cos(t)+.006*z**2.1,r*np.sin(t)-.004*z**2.7,z*height))


def berry(p,finish,seed,place,angle,rng):
    p.local(place,zr(angle)@yr(.25+rng.uniform(-.11,.22)))
    scale=rng.uniform(.904,1.051)
    z=np.linspace(-.23,pi/2,27)[:,None]
    a=np.linspace(0,tau,38,endpoint=False)[None,:]
    def size(u):return .021*scale*np.cos(u)*(1.-.423*np.sin(u))
    def height(u):return (.046*np.sin(u)+.0088)*scale
    r=size(z)*(1.+.031*np.cos(4*a+z))
    p.panel(finish,vec(r*np.cos(a),r*np.sin(a),height(z)))
    for j,n in enumerate((12,11,10,8,6,4)):
        for k in range(n):
            phi=tau*(k+.45*(j%2)+rng.uniform(-.043,.043))/n
            u=(j-.28)*.231+rng.uniform(-.021,.021)
            radius=size(u)*(1.+.031*cos(4*phi+u))-.00023
            p.oval(seed,[radius*cos(phi),radius*sin(phi),height(u)],[.00063,.00057,.00108],5,4,zr(phi)@yr(-.085*j-.173))


def layers(root):
    rng=np.random.default_rng(2964)
    china=mat('Arita | bone','f7eee4',.273,.43,coat=.71)
    gild=mat('Arita | vermeil','ffbe56',.239,metal=.738)
    biscuit=mat('Genoise','e3994d',.615,.28,bump=(126.,.38,.00124))
    dairy=mat('Chantilly','fff3dc',.343,.356,sss=.239,bump=(116.,.074,.00061))
    coulis=mat('Coulis','b80e23',.269,.367,sss=.143,coat=.385)
    fruit=mat('Tochiotome','eb1810',.212,.48,sss=.161,coat=.337,bump=(97.,.174,.00067))
    seed=mat('Achenes','ffc156',.368,.273,sss=.174)
    p=Parts()
    p.lathe(china,[(0,.086),(.003,.089),(.007,.086),(.015,.066),(.046,.059),(.056,.08),
                   (.058,.187),(.06,.202),(.066,.207),(.071,.207),(.076,.202),(.078,.183),(.077,.16)],n=126)
    for radius,z in [(.085,.009),(.206,.066),(.194,.078)]:
        p.ring(gild,(0,0,z),radius,.00129,108)
    p.lathe(dairy,[(.076,.146),(.078,.159),(.081,.164),(.107,.165),(.12,.156),(.174,.156),(.191,.163),(.2,.156)],n=127)
    for z in [.092,.145]:
        p.lathe(biscuit,[(z,.156),(z+.001,.164),(z+.003,.166),(z+.018,.166),(z+.021,.163)],n=108)
    p.lathe(coulis,[(.11,.161),(.112,.167),(.121,.168),(.135,.167),(.137,.161)],n=108)
    p.lathe(dairy,[(.125,.156),(.126,.167),(.145,.167),(.149,.163)],n=108)
    # Slightly irregular glaze running over the cut sponge.
    a=np.linspace(0,tau,280,endpoint=False)[None,:]
    d=.171-.009*np.cos(17*a+.47)-.0043*np.sin(6*a)-.0027*np.cos(31*a)
    heights=np.concatenate((d+.005,d,d+.001,d+.004,d*0+.183,d*0+.196,d*0+.202,d*0+.204))
    r=np.array([.162,.164,.166,.168,.169,.168,.164,.152])[:,None]
    p.panel(dairy,vec(r*np.cos(a),r*np.sin(a),heights))
    for j in range(20):
        a=tau*(j+.12)/20.
        pos=(.134*cos(a),.134*sin(a),.202)
        if j%2:cream(p,dairy,pos,a,.0246,rng.uniform(.034,.051))
        else:berry(p,fruit,seed,pos,a,rng)
    for j in range(58):
        a=j*tau/58.
        cream(p,dairy,(.166*cos(a),.166*sin(a),.078),a,.0114,.0145)
    p.bake('Birthday | shortcake',root)


def haze():
    m=mat('Cooling wick | smoke','e6ecff',.738)
    tree=m.node_tree
    bs=tree.nodes.get('Principled BSDF')
    clear=tree.nodes.new('ShaderNodeBsdfTransparent')
    blend=tree.nodes.new('ShaderNodeMixShader')
    tree.links.new(clear.outputs[0],blend.inputs[1])
    tree.links.new(bs.outputs[0],blend.inputs[2])
    tree.links.new(blend.outputs[0],tree.nodes['Material Output'].inputs['Surface'])
    return m,blend.inputs[0]


class Cake:
    def __init__(self,s,shot,positions):
        self.shot=shot
        self.positions=positions
        self.s=s
        self.root=root=blank('House special | happy birthday')
        layers(root)
        rng=np.random.default_rng(2103)
        p=Parts()
        wax=[mat('Sugar stripe '+str(i),hex_,.417,sss=.167) for i,hex_ in
             enumerate(('e63548','31a9d3','f4901a','86c949','ff6ab2'))]
        milk=mat('Wax stripe','fff8e3',.48,sss=.231)
        black=mat('Cotton wick','311420',.643)
        light=lit('Flame | heart','fff5b0',14.3)
        fire=lit('Flame | amber','ff7709',7.42)
        halo=lit('Flame | base','ff4626',3.43)
        coords=[]
        for k,(num,radius) in enumerate([(13,.0921),(8,.054),(3,.0221)]):
            for j in range(num):
                a=tau*(j+.23*k)/num
                x,y=radius*cos(a),radius*sin(a)
                height=.274+.0122*k+rng.uniform(-.009,.011)
                coords.append((x,y,height+.0063))
                p.local((x,y,.202))
                h=height-.202
                p.lathe(wax[(j+2*k)%5],[(0,.0042),(h-.002,.0042),(h,.0037)],n=13)
                q=np.linspace(0.,1.,44)
                p.cord(milk,vec(.00416*np.cos(26*q),.00416*np.sin(26*q),.002+(h-.004)*q),.00069,5)
                p.rod(black,[0,0,h],[.00061,.0004,h+.0071],.00082,5)
        p.bake('Two dozen candles',root)
        self.flames=[]
        self.curls=[]
        for j,(x,y,z) in enumerate(coords):
            burn=.653-.377*y+rng.uniform(-.009,.007)
            self.flames.append((j,burn,blank('Flame '+str(j),root,(x,y,z))))
            p.local()
            p.lathe(fire,[(0,.001),(.002,.0041),(.006,.00591),(.011,.0053),(.02,.0036),(.032,.00088),(.037,.0001)],n=11)
            p.lathe(light,[(.003,.0031),(.006,.00624),(.011,.00567),(.017,.00474),(.024,.00312),(.034,.00082)],n=13)
            p.lathe(halo,[(0,.0009),(.002,.00466),(.004,.00514)],n=11)
            for o in p.bake('Wax light',self.flames[-1][2]):o.visible_shadow=False
            if j%3==1 and shot!='10':
                m,factor=haze()
                q=np.linspace(0.,1.,28)
                vertices=tube(vec(q*0,q*0,q*.183),.004,7)
                o=geom('Wisp of smoke',vertices,grid(28,7,True,True),m,parent=root,recalc=False)
                o.visible_shadow=False
                self.curls.append((j,burn,np.array([x,y,z]),o,factor,q))
        self.lamps=[]
        for i,y in enumerate([-.062,.061]):
            lamp_=dot(s,'Candlelight '+str(i),(.0,y,.326),1.,.068,(1.,.347,.067))
            owner=next(o for o in s.objects if o.type=='LIGHT' and o.data==lamp_)
            owner.parent=root
            self.lamps.append(lamp_)

    def __call__(self,i,u):
        if self.positions is not None:self.root.location=self.positions[i-1]
        else:self.root.location=CAKE_POSITION
        n=i/25.
        phase=u if self.shot=='26' else (.917+n/9.28 if self.shot=='27' else -.13)
        energy=0.
        for j,stop,obj in self.flames:
            a=19.842*n+j*3.61
            gust=ease(phase,stop-.074,stop-.008)
            size=1.-ease(phase,stop-.022,stop+.006)
            obj.hide_render=size<.001
            for wick in obj.children:wick.hide_render=obj.hide_render
            if not obj.hide_render:
                scale=size*(.894+.154*sin(a)+.094*sin(.771*a+1.3*j))
                obj.scale=(size,size,scale)
                obj.rotation_euler=(.144*sin(a*.5)+1.197*gust,.073*cos(a*.855)+.226*gust*sin(a),0.)
                energy+=scale
        for j,stop,origin,o,f,q in self.curls:
            age=(phase-stop)*9.28
            o.hide_render=age<=0 or age>4.26
            if not o.hide_render:
                b=age*3.735+j*4.134-q*8.51
                intensity=(1.-ease(age,1.363,4.26))*ease(age,.0,.24)
                curl=ease(age,.0,1.04)
                path=origin+vec((.004+.024*q)*np.sin(b)*q+.032*q*q*cos(.62*j),
                              -.058*q*curl+.015*np.cos(b)*q,
                              (.147+.03*age)*q*curl+.067*np.maximum(0.,age-1.9)+.012*np.cos(b)*q)
                radii=(.0012+.0077*q**.74)*(.5+.5*intensity)*(.23+.77*np.sin(q*pi))
                setco(o.data.vertices,tube(path,radii,7))
                o.data.update()
                f.default_value=.163*intensity
        for j,light in enumerate(self.lamps):
            light.energy=(.241+.032*sin(n*14.12+j*.62))*energy
