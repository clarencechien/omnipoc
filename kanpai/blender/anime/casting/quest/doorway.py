"""Entry and farewell. The camera crosses the threshold with the lead."""
from stage import *
from alley import Alley
from players import Performance,Troupe,track,sweep,pulse,blink,deg,cross


def arrival(work):
    t=Performance(work,'02','Lead','30b',lambda u:.071+.756*u-.151*sweep(u,.43,.922)+.025*sweep(u,.839,1))
    u=t.u
    transfer=sweep(u,.78,.884)
    x=t.world[:,0,3].copy()
    x+=2.998-x[-1]
    y=.105-.413*sweep(u,.18,.53)+.416*sweep(u,.54,.89)
    t.world[:,0,3]=x
    t.world[:,1,3]=y
    t.world[:,2,3]=.015+.188*transfer
    t.world[:,:3,:3]=zr(deg(90.-8.*pulse(u,0,.19,.29,.49)+12.*pulse(u,.53,.68,.79,.933)))
    reach=sweep(u,.515,.747)
    duck=sweep(u,.764,.924)
    t.sway(7*reach+2.1*np.sin(14*u),14*duck-3.66*reach,-3*reach)
    t.head(-21*pulse(u,.037,.241,.385,.603)+9*reach,3.+6.3*pulse(u,.18,.27,.47,.619)-13*duck,
           2.4*np.sin(u*8.57)+2*reach,.21)
    relax=sweep(u,.26,.452)
    t.acting(smile=.14+.5*relax+.04*np.sin(u*14),jaw=.032+.082*relax+.034*np.sin(u*25)**2,
             blink=blink(u,.142,.541,.88,width=.024),look_x=-.42*pulse(u,0,.124,.411,.49)+.27*reach,
             look_up=.343*pulse(u,.08,.18,.635,.692)-.12*duck,brows=.082+.26*pulse(u,.07,.15,.32,.43),
             cheek=.176+.239*relax,round=.082,asym=.118)
    crest=sweep(u,.748,.881)
    release=sweep(u,.91,1.052)
    target=vec(-.249+.019*crest,-.34+.181*crest-.145*release,1.582+.064*crest-.04*duck-.269*release)
    pole=vec(-.799,.27-.17*reach,-.38-.39*reach)
    t.solve_arm(-1,target,roll=28*reach,amount=reach,arc=.169,open_hand=True,twirl=18*reach,
                direction=vec(-.063,-.74+.49*crest-.38*release,.93),shoulder=yr(.22*reach)@zr(.18*reach),pole=pole)
    return t


class Arrival(Alley):
    def __init__(self,shot,work,preview):
        super().__init__(shot)
        self.players=Troupe(self.s,work,preview)
        self.lead=t=arrival(work)
        self.players.add(t)
        self.head=t.world_at('Skull',1)
        self.tip=t.world_at('Finger.3.3.R',1)
        from joints import lowpass
        self.rail=lowpass(self.head,48)
        self.flank=lamp(self.s,'Last daylight',(-1.45,-1.976,2.287),(.18,.11,1.434),53,1.66,(.85,.911,1))
        lamp(self.s,'Restaurant key',(2.25,-1.492,2.05),(.184,0,1.458),68,(1.22,1.42),(1,.663,.371))
        lamp(self.s,'Rim',(.228,1.773,2.61),(-.214,.05,1.4),118,(2.01,.476),(1,.456,.187))
    def goto(self,i,u):
        super().goto(i,u)
        self.players.pose(i)
        h=self.head[i-1]
        for o,sign in self.sliders:o.delta_location.y=-sign*.882*ease(u,.512,.862)
        for j,o in enumerate(self.entrance):
            gain=(.18,.91,1.,1.06,.23)[j]
            lift=ease(u,.716+.022*abs(j-2),.903+.011*abs(j-2))
            o.rotation_euler.x+=gain*(1.046*lift-.085*sin(u*28)*lift)
            o.rotation_euler.y=(2-j)*.055*lift
        if i<=65:
            a=(i-1)/64.
            c=self.rail[i-1]+lerp((1.369,-1.297,-.271),(.736,-1.304,.026),a)
            p=self.rail[i-1]+lerp((.197,.01,-.109),(.144,-.008,-.005),a)
            point_camera(self.cam,c,p,48+3*a,2.91,h+np.array([.082,-.081,.004]))
        elif i<=111:
            a=(i-66)/45.
            c=lerp((-.874,-1.711,1.328),(.364,-1.471,1.486),a)
            p=lerp((1.939,.073,1.628),(2.239,-.073,1.714),a)
            point_camera(self.cam,c,p,32+5*a,3.64,lerp((2.366,.04,1.958),h,ease(a,.11,.719)))
        else:
            a=(i-112)/34.
            c=lerp((.731,-1.336,1.569),(1.662,-.379,1.635),a)
            p=lerp((2.233,-.088,1.82),(3.742,.107,1.664),ease(a))
            point_camera(self.cam,c,p,43.-6*a,3.71,lerp((2.28,-.122,1.88),h,ease(a,.39,.96)))
    def close(self):
        self.players.close()


class Farewell(Alley):
    def __init__(self,shot,work,preview=False):
        from gait import homeward
        super().__init__(shot)
        self.players=Troupe(self.s,work,preview)
        for name in ['Junior','Pony','Lead','Senior','Bob']:
            t=homeward(work,name)
            self.players.add(t,detail=.734 if name=='Lead' else .549,winter=name=='Lead')
        lamp(self.s,'Street lamp',(-1.436,-2.614,2.791),(.381,.374,1.32),184.,2.42,(1.,.698,.48))
        lamp(self.s,'Sky',(-1.37,3.31,3.54),(.134,.227,.734),113.,1.921,(.556,.661,1.))
        lamp(self.s,'Light from the bar',(2.17,.141,2.294),(.173,.221,1.21),151.,(1.444,1.025),(1.,.48,.21))
        if preview:
            self.s.render.use_simplify=True
            self.s.render.simplify_subdivision_render=1
    def goto(self,i,u):
        super().goto(i,u)
        self.players.pose(i)
        for o,sign in self.sliders:o.delta_location.y=-.782*sign*(1.-ease(u,.13,.642))
        c=lerp((-2.082,-2.858,1.232),(-2.16,-1.604,1.061),u)
        f=lerp((1.012,.087,.96),(-.462,2.579,.914),u)
        point_camera(self.cam,c,f,29.61-.473*u,6.041,f+[0.,0.,.386])
    def close(self):self.players.close()
