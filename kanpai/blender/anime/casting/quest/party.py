"""Return visits to the timber restaurant. Matched camera heights and eyelines."""
from stage import *
from location import load
from art import dress
from players import Troupe
from dining import head_pos,pour
import celebrate as cast


def uchiwa():
    root=blank('Bamboo and washi | house fan')
    p=Parts()
    stock=surface('Handlaid washi','ffeed2',.732,amp=.00027,strength=.129)
    red=mat('Vermilion seal','d72b1b',.457)
    blue=mat('Indigo paper rim','272338',.378)
    bamboo=wood('Smoked bamboo','903c13','e5a04a',(38.,38.,.87),.39)
    gold=mat('Fan | gilt pin','ffba61',.281,metal=.757)
    p.lathe(bamboo,[(-.097,.009),(-.095,.0125),(-.087,.0127),(-.073,.0116),(.068,.0121),(.123,.0082),(.157,.004)],n=18)
    for z in [-.084,-.073,.071,.085]:
        p.ring(gold,[0,0,z],.012 if z<0 else .0116,.00138,22)
    p.local((0,0,.227),xr(pi/2))
    p.lathe(stock,[(-.003,.123),(-.0022,.128),(.0016,.129),(.003,.126)],n=96)
    p.ring(blue,[0,0,0],.129,.00345,86)
    for j in range(-12,13):
        a=j*.106
        q=np.linspace(0,1,18)
        r=.254*cos(a*.91)
        path=vec(np.sin(a)*q*r,-.141+q*r*np.cos(a),-.0034+.0033*(1-q)**7)
        p.cord(bamboo,path,.00107+.00047*(1-q),6)
    for s in (-1.,1.):
        z=s*.005
        p.lathe(red,[(z-.0007,.065),(z+.0007,.065)],(0,.006,0),n=67)
        p.ring(gold,[0,.006,z],.069,.00114,67)
        for i in range(19):
            a=pi*(i-9)*.091
            p.rod(gold,[sin(a)*.078,cos(a)*.078+.006,z],[sin(a)*(.102+.011*(i%2)),cos(a)*(.102+.011*(i%2))+.006,z],[.0021,.00046])
    p.bake('Paper ribs',root)
    label('乾杯',mat('Unprinted lettering','fff6d8',.62),(0,-.006,.235),.105,parent=root,serif=True)
    return root


class Party:
    def __init__(self,shot,work,preview=False):
        self.shot=shot
        s=self.s=load('11')
        s.frame_end=LENGTH[shot]
        release_cameras(s)
        self.old=set(s.objects)
        self.cam=camera(s,'Long table '+shot)
        self.cam.data.clip_start=.045
        self.players=Troupe(s,work,preview)
        self.actors=self.players.actors
        self.drivers=[]
        self.effects=[]
        self.mugs=[]
        group=['Junior','Senior']
        if shot=='09':
            lead=cast.captain(work)
            self.drivers.append((uchiwa(),lead.fan))
            self.mugs=[(-.421,.243,3.0),(.426,.227,.11),(-.012,.332,.11)]
        elif shot in ('12','28b'):
            lead=cast.encore(work,shot)
            wristwatch(self.drivers,lead)
            self.mugs=[(-.452,.213,3.11),(.457,.241,-.03)]
        elif shot in ('13','28c'):
            lead=cast.sip(work,shot)
            self.mugs=[(-.47,.218,3.094),(.474,.255,.11)]
        elif shot in ('10','26','27'):
            lead=cast.birthday(work,shot)
            if shot=='27':group+=['Bob','Pony']
            self.mugs=[(-.436,.266,3.0),(.434,.256,.06)]
        else:
            raise ValueError(shot)
        drink=shot in ('13','28c')
        hero=self.players.add(lead,detail=1. if drink or shot in ('12','28b') else .916,drinks=drink)
        if drink:drawdown(hero)
        for name in group:
            t=cast.neighbours(work,shot,name)
            self.players.add(t,detail=.638)
        self.lead=lead
        self.new=set(s.objects)-self.old
        self.art=dress(s,self)
        self.head={k:head_pos(a.take) for k,a in self.actors.items()}
        for x,y,a in self.mugs:pour((x,y,.817),a)
        if shot in ('10','26','27'):
            from confection import Cake
            positions=None
            if shot=='10':
                server=cast.delivery(work)
                visible=set(s.objects)
                self.players.add(server,sleeve=True,drinks=False)
                self.serving=[o for o in set(s.objects)-visible if not o.hide_render]
                positions=server.platter
            self.effects.append(Cake(s,shot,positions))
        s.render.image_settings.compression=12
        s.cycles.diffuse_bounces=2
        s.cycles.max_bounces=5
        s.cycles.seed=1976
        s['glow']=.946
        if preview:
            s.render.use_simplify=True
            s.render.simplify_subdivision_render=1

    def goto(self,i,u):
        self.players.pose(i)
        self.art.pose(i,i)
        for root,matrix in self.drivers:root.matrix_world=Matrix(matrix[i-1].tolist())
        for event in self.effects:event(i,u)
        cam=self.cam
        shot=self.shot
        if shot=='09':
            point_camera(cam,(-.267,-2.384,1.578),(-.043,.631,1.289),47.1,5.516,(0,.69,1.41))

        if shot=='10':
            # The close shot only builds the two serving arms. Keep the
            # cropped rig out of the reverse angle, including garment meshes.
            for part in self.serving:part.hide_render=i>=62
            if i<62:
                t=(i-1)/60.
                v=ease(t,.08,.94)
                pos=self.effects[0].positions[i-1]
                cam.data.clip_start=1.104+pos[1]-.319*v
                point_camera(cam,(-.043,-1.337+.231*v,1.244-.128*v),pos+[0.,0.,.222],
                             61.43+7.61*v,4.171,pos+[0.,-.031,.271])
            else:
                cam.data.clip_start=1.271
                v=(i-62)/156.
                point_camera(cam,(.047-.106*v,-2.179+.167*v,1.516-.161*v),(.0,.652,1.091+.021*v),
                             47.39+2.867*v,5.619,(.0,.713,1.24))
        if shot=='26':
            v=ease(u,.179,.726)
            point_camera(cam,(-.192+.352*v,-2.374+.751*v,1.383-.293*v),(.0,.633,1.101+.012*v),
                         51.2+5.4*v,5.52,(.0,.624,1.201))
        if shot=='27':
            cam.data.clip_start=1.18
            point_camera(cam,(-.37+.69*u,-3.416-.221*u,1.753+.251*u),(.0,.073,1.049),36.4-1.3*u,
                         6.63,(0.,.49,1.1))

        if shot in ('12','28b'):
            if shot=='28b' and 28<=i<=53:
                m=self.lead.watch[i-1]
                z=m[:3,2]
                focus=m[:3,3]+.045*z
                point_camera(cam,focus+.365*z+np.array([.043,-.069,.0]),focus,73.21,7.32,focus)
                # Over the wearer's shoulder, 12 o'clock toward the fingers.
                cam.rotation_quaternion.rotate(Quaternion(Vector(z),pi))
            else:
                push=.0 if shot=='12' else u
                point_camera(cam,(-.117+.16*push,-1.716,1.332),(-.021,.661,1.19),61.2+3.16*push,4.183,
                             (0.,.697,1.264))
        if shot in ('13','28c'):
            if shot=='13' and i<=140:
                v=(i-1)/139.
                point_camera(cam,(.162-.081*v,-1.994+.291*v,1.316+.043*v),(-.021,.609,1.172+.062*v),
                             63.3+6.81*v,4.345,(0.,.672,1.205))
            else:
                # Cross on his eyeline into the cooler reflected light.
                v=(i-141)/106. if shot=='13' else u
                point_camera(cam,(-.174-.308*v,-1.111+.527*v,1.351+.022*v),
                             (.061+.054*v,.797,1.224+.034*v),66.2-2.37*v,4.39,self.head['Lead'][i-1])

    def close(self):
        self.players.close()


def wristwatch(drivers,t):
    root=blank('23:51 | kinetic wristwatch')
    # The base is aligned to the ulna. Local +Z is the normal of the dial.
    band=surface('Calfskin | strap','392421',.432,amp=.000173,scale=48)
    steel=mat('Brushed case','ece6cc',.231,.54,metal=.831)
    dark=mat('Lapis dial','16273e',.263,.44,metal=.291,coat=.514)
    edge=mat('Rose gold','dda156',.191,.54,metal=.734)
    light=lit('Enamel','feefc8',.524)
    ruby=mat('Seconds','ed4938',.213,.485,metal=.514,emit=.071)
    p=Parts()
    p.local((0,0,0),yr(pi/2))
    p.lathe(band,[(-.015,.031),(-.015,.035),(-.014,.0361),(.014,.0361),(.015,.035),(.015,.031),(-.015,.031)],n=51)
    for a in [.012,-.012]:
        z=np.linspace(0,2*pi,96)
        for i in range(0,len(z)-1,2):
            p.rod(edge,[.0361*cos(z[i]),.0361*sin(z[i]),a],[.0361*cos(z[i+1]),.0361*sin(z[i+1]),a],.00039,5)
    p.local()
    p.lathe(steel,[(.031,.024),(.033,.031),(.038,.032),(.044,.032),(.046,.031),(.046,.026)],n=79)
    p.ring(edge,(0.,0.,.0456),.0294,.00136,72)
    p.lathe(dark,[(.0451,.028),(.0461,.0286)],n=78)
    for i in range(60):
        a=i*tau/60
        r=.0237 if i%5==0 else .0257
        p.local((r*sin(a),r*cos(a),.0463),zr(-a))
        p.box(light if i%5==0 else edge,(0.,0.,0.),(.00217,.00641,.00046) if i%5==0 else (.00051,.00212,.00025))
    p.local()
    p.rod(steel,[-.031,0.,.039],[-.035,0.,.039],.0051,19)
    p.oval(edge,[-.035,0.,.039],[.00174,.00436,.00436])
    p.oval(edge,(0.,0.,.0477),(.00214,.00214,.00179))
    minute=51 if t.shot=='12' else 58
    for deg_,r,thick,z in [((11+minute/60.)*30.,.01489,.00214,.04691),(minute*6.,.021,.0017,.04756)]:
        a=radians(deg_)
        p.rod(light,[0,0,z],[r*sin(a),r*cos(a),z],[thick,thick*.52])
    p.bake('Last train',root)
    tick=blank('Watch | sweep')
    p.rod(ruby,[0,-.0064,.0485],[0,.025,.0485],.00067,9)
    p.bake('Seconds',tick)
    from joints import rigid
    drivers.append((root,t.watch))
    drivers.append((tick,t.watch@rigid(zr(-.10472*(24+t.t)),[0.,0.,0.])))


def drawdown(a):
    """A second, independently keyed shape layered over the liquid slosh."""
    from performer import keys
    t=a.take
    for ob in a.drinks['.R'].children_recursive:
        if ob.type!='MESH' or not ob.data.shape_keys:continue
        if not ob.name.startswith(('Head |','Sunlit amber','Foam | collar','Carbonation')):continue
        points=np.empty((len(ob.data.vertices),3),'f')
        ob.data.vertices.foreach_get('co',points.ravel())
        foam=ob.name.startswith(('Head | bubbles','Head | pour','Foam | collar'))
        weight=smooth((points[:,2]+.07)/.119)
        empty=points.copy()
        empty[:,2]-=.033*weight
        if foam:
            empty[:,2]-=.012+.371*(points[:,2]-.086)
            empty[:,:2]=np.array([.1202,0.])+.934*(empty[:,:2]-[.1202,0.])
        key=ob.shape_key_add(name='A long sip',from_mix=False)
        key.data.foreach_set('co',empty.ravel())
        keys(ob.data.shape_keys,'value',t.swallow,'Cooling drink',key)
        if foam:
            flat=points.copy()
            flat[:,2]-=.004+np.maximum(0.,points[:,2]-.083)*.271
            key=ob.shape_key_add(name='Foam settles',from_mix=False)
            key.data.foreach_set('co',flat.ravel())
            keys(ob.data.shape_keys,'value',smooth((t.u-.06)/.187)*(1.-t.swallow),'Cooling drink',key)
