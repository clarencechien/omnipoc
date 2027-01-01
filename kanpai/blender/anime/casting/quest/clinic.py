"""The doctor's consultation. Paper, glass cabinets and a moving stethoscope."""
from stage import *
from handpose import Hand
from players import Performance,Troupe,cross,sweep,pulse,track,blink,deg
from joints import point,rigid,frame,T,mul
from gestures import sheet_grip,number_one,hang
from workplace import pad,plant,studio,Desk,windows


def finish_hem(a, panels, outer, inner):
    """Turn under the lower facing where the seated coat rests on each thigh."""
    from deform import skin
    from drape import normals
    from joints import smooth

    for p in panels:
        if not p.name.startswith("Coat forepart"):
            continue
        # Ease the stiffened placket along the grain and across the knee.
        # The upper fastenings and the sewn centre back remain pinned.
        r = p.rows[:, None] / (len(p.q) - 1)
        c = p.cols[None, :] / (p.q.shape[1] - 1)
        weight = smooth((r - .503) / .237) * (1 - smooth((c - .552) / .182))
        posed = skin(a.take, p.grid, p.groups) + outer[:, p.assign]
        target = posed.copy()
        for _ in range(6):
            target[:, 1:-1] += .233 * (target[:, 2:] + target[:, :-2] - 2 * target[:, 1:-1])
            target[:, :, 1:-1] += .226 * (
                target[:, :, 2:] + target[:, :, :-2] - 2 * target[:, :, 1:-1]
            )
            target[:, -1] += .27 * (target[:, -2] - target[:, -1])
            target[:, :, 0] += .123 * (target[:, :, 1] - target[:, :, 0])
        shift = (target - posed) * weight[..., None]
        drop = .028 if a.senior else .013
        shift[..., 2] -= drop * smooth((r - .73) / .27) * (1 - smooth((c - .218) / .213))

        # Turn the lining just inside the folded edge. Limit local peaks
        # in the layer separation to the cloth thickness plus the air gap.
        layer = outer[:, p.assign] - inner[:, p.assign]
        gap = np.linalg.norm(layer, axis=-1, keepdims=True).clip(
            p.thickness + .0006, p.thickness + .0021
        )
        normal = normals(p, posed + shift)
        bound = weight[..., None] * (.94 + .06 * smooth((r - .817) / .132))[..., None]
        tangent = target[:, -2:-1] - target[:, -1:]
        inset = .41 * tangent * smooth((r - .901) / .099)[..., None]
        outer[:, p.assign] += shift
        inner[:, p.assign] += shift + bound * (layer - gap * normal + inset)


def consultation(work,who):
    t=Performance(work,'15',who,'19',lambda u:.12+.176*u)
    t.finish_hem=finish_hem
    u=t.u
    offer=sweep(u,.013,.314)
    read=pulse(u,.093,.267,.398,.468)
    recoil=track([(0,0),(.369,0),(.487,1),(.562,.813),(.639,.976),(.814,.398),(1,.411)],u)
    relief=sweep(u,.662,.87)
    phase=t.phase
    if who=='Senior':
        t.locate((-.671,.098,0),55.8)
        t.sway(4.116*offer,4.16*offer-5.63*relief,-2.18*offer+1.37*np.cos(phase))
        t.head(19.42-22.*read+3.3*relief,-2.4-6.71*read+5.54*relief-3.11*np.sin(19*u),
               -5.1+1.707*np.cos(t.phase),.14)
        t.acting(press=.012,wide=.06+.197*recoil-.11*relief,
                 smile=.251+.094*offer+.512*relief,cheek=.214+.26*relief,
                 blink=blink(u,.072,.47,.879,width=.024),jaw=.19+.121*np.sin(u*42)+.164*relief,
                 round=.11+.034*np.cos(18*u),asym=.134*np.sin(phase),brows=.111+.273*recoil,
                 look_x=.17-.231*read,look_up=-.057-.287*read+.046*recoil)
        destination=vec(.224+.055*offer,-.362-.117*offer,1.038+.072*offer+.017*np.sin(11*u))
        tilt=xr(deg(-7.6+7.21*offer+3.12*np.sin(11*u)))
        rotation=zr(deg(-25.4+12.3*offer))@tilt@yr(deg(-17.7+6.2*offer+1.23*np.cos(15*u)))
        here=sheet_grip(t,1,destination,T(t.world[:,:3,:3])@rotation,
                        pole=[.078,.131,-.731],twirl=-19.*offer,
                        shoulder=yr(-.116*offer)@zr(-.126*offer))
        t.report=rigid(rotation,point(t.world,here)+mul(rotation,[.126,0.,-.061]))
        t.scope=t.world@rigid(t.R['Chest'],t.at('Chest',1)+mul(t.R['Chest'],[0.,-.083,.017]))
        other=t.at('Arm.R')+vec(-.037+.147*offer,-.32-.068*offer,-.219+.102*offer+.016*np.cos(phase))
        t.solve_arm(-1,other,palm=yr(-1.37)@Hand(t.who,-1,'explain',t.F).B,pole=[-.721,.381,-.642],
                    open_hand=True,direction=[.23,-1,.16])
    else:
        t.locate((.622,.064,0),-49.3)
        t.sway(5*read-9.53*recoil,-9.6+9.6*read-18.829*recoil+1.239*np.cos(phase)+2.1*relief,
               -3.142*read+5.142*recoil-6.615*relief)
        t.head(-5.-11.84*read-12.07*recoil,1.56-7.68*read-4.78*recoil+6.51*relief,
               4.6-7.6*read+6.946*recoil,.074)
        jump=pulse(u,.382,.458,.584,.758)
        t.acting(jaw=.126+.396*jump+.413*relief+.119*relief*np.cos(41*u),smile=.216+.696*relief-.175*jump,
                 cheek=.174+.511*relief,press=.15*read,brows=.084-.347*read+.691*jump+.361*relief,
                 round=.116+.688*jump,blink=np.maximum(blink(u,.198,.628,.926,width=.026),.42*relief),
                 wide=.73*jump,look_x=-.16-.17*recoil,look_up=-.226-.251*recoil+.316*relief,asym=-.164+.242*relief)
        high=pulse(u,.382,.491,.748,1.09)
        reach=vec(-.184+.095*high,-.326-.121*read+.071*high,.879+.029*read+.241*high)
        dest=unit(vec(-.153+.27*high,-1.+.822*high,.216+.713*high))
        number_one(t,-1,reach,dest,pulse(u,.064,.271,.377,.59),[-.68,.27,-.735],18.*high,11.+14*high)
        other=vec(.234-.121*high,-.277+.04*high,.79+.257*high)
        t.solve_arm(1,other,direction=vec(-.156-.48*high,-.97+.75*high,.029+.846*high),
                    open_hand=True,roll=11*high,pole=[.728,.418,-.66],twirl=-8.*high)
        t.vocal=.746-.52*jump
    return t


def chart():
    p=Parts()
    root=blank('Checkup report')
    paper=mat('Report paper','fff7e5',.593)
    ink=mat('Report ink','214155',.524)
    teal=mat('Measured','159994',.581)
    red=mat('Review','dd3b2d',.581)
    straw=mat('Line','a7bdc2',.469)
    pad(p,paper,(0.,0.,0.),(.252,.332,.0013),.005,.00036,xr(pi/2))
    label('健康診断',ink,(-.041,-.00106,.132),.059,serif=True,parent=root)
    p.box(teal,(0,-.001,.107),(.209,.0004,.0047))
    for j in range(6):
        z=.076-j*.036
        flagged=j in (2,3)
        for k in range(2):
            p.box(ink if k==0 else straw,(-.071-.006*k,-.001,z-.007*k),(.066-.012*k,.00047,.0035-.0009*k))
        p.box(straw,(.032,-.001,z-.001),(.106,.00046,.0107))
        length=[.047,.061,.105,.092,.058,.067][j]
        p.box(red if flagged else teal,(-.021+length*.5,-.00141,z-.001),(length,.00045,.0118))
        if flagged:
            p.oval(red,(.1,-.0014,z),(.0065,.0006,.0065),14)
    p.local((.089,-.0016,-.129),xr(pi/2))
    p.ring(red,(0,0,0),.0187,.00128,36)
    label('再',red,(.089,-.0019,-.1294),.049,parent=root)
    p.bake('Panel | clinical report',root,flat=True)
    return root


def stethoscope():
    root=blank('Stethoscope')
    silver=mat('Stainless steel','cee7ed',.207,.54,metal=.831)
    dark=mat('Auscultation tubing','103455',.459)
    p=Parts()
    for s in [-1,1]:
        p.cord(dark,[[.067*s,.022,.034],[.087*s,-.017,.049],[.108*s,-.082,.017],
                     [.125*s,-.165,-.043],[.108*s,-.196,-.108],[.063*s,-.213,-.172],[0.,-.209,-.189]],.00654,12)
        p.cord(silver,[[.068*s,.021,.036],[.069*s,-.041,.053],[.048*s,-.064,.06]],.00438,9)
        p.oval(dark,(.051*s,-.064,.06),(.011,.009,.01))
    p.cord(dark,[[0.,-.209,-.189],[.029,-.208,-.244],[.069,-.211,-.253],[.096,-.206,-.192]],.00652,9)
    p.local((.096,-.203,-.166),xr(1.56))
    p.lathe(silver,[(-.021,.007),(-.006,.026),(.003,.03),(.007,.028)],n=41)
    p.ring(dark,(0.,0.,.007),.02836,.00237)
    p.lathe(dark,[(.007,.023),(.008,.022)])
    p.bake('Auscultation',root)
    return root


def dispensary(s):
    p=Parts()
    finish=mat('Ivory | clinic','e1ddd2',.597)
    turquoise=mat('Blue cabinets','83b6ba',.417,.41,coat=.13)
    cloud=mat('Painted plaster','e7e8df',.694)
    chrome=mat('Nickel','aaaeb3',.228,.524,metal=.821)
    side=mat('File drawer','c5d2d4',.462)
    blue=mat('Ink | clinic','1c5168',.704)
    claret=mat('Hospital label','dc372d',.458)
    p.box(cloud,(.71,1.497,1.52),(4.2,.149,3.36))
    p.box(finish,(.731,1.135,.903),(4.12,.541,.051))
    p.box(side,(.721,1.194,.436),(4.11,.447,.87))
    for j in range(8):
        x=.728+.488*(j-3.5)
        for i in range(4):
            z=.131+.211*i
            p.box(turquoise if j%3!=2 else finish,(x,.949,z),(.479,.049,.204))
            p.box(chrome,(x,.914,z+.047),(.211,.028,.02))
        if j<5:continue
        p.box(side,(x,1.211,1.967),(.48,.348,.944))
        for a in range(3):
            z=1.546+.291*a
            p.box(finish,(x,1.031,z),(.478,.206,.027))
            for k in range(3):
                p.box(blue if k%2==1 else turquoise,(x+(k-1)*.114,1.,z+.139),(.109,.116,.225))
                p.box(cloud,(x+(k-1)*.114,.94,z+.14),(.084,.002,.041))
    pad(p,finish,(-.047,1.392,1.452),(.556,.721,.034),.021,.006,xr(pi/2))
    label('健診室',blue,(-.047,1.373,1.702),.165,serif=True,spacing=1.12)
    for i in range(3):
        p.box(turquoise if i!=2 else claret,(-.076-.017*i,1.37,1.559-.073*i),(.375-.034*i,.002,.014))
    for j,w in enumerate([.029,.026,.02,.016,.014,.014]):
        x=.491+.126*j
        p.local((x,1.096,.932))
        p.lathe(turquoise if j%2 else finish,[(0.,w),(.114,w),(.136,w*.701),(.146,w*.701)],n=21)
        p.lathe(blue,[(.142,w*.861),(.169,w*.861)],n=17)
    p.local()
    p.bake('Exam room',edge=.0024)
    windows(False,angle=pi*.45,depth=2.25)
    plant((-1.046,1.127,.928),.841,91,'c7caad')
    plant((1.183,1.175,.926),.628,56,'eaf4ed')
    for i in range(24):
        p.box(finish,(-1.915,.134,.926+i*.082),(.11,3.4,.009),yr(-.433))
    p.bake('Slatted blinds')
    lamp(s,'Sunny window',(-1.887,-.33,2.49),(.051,.439,1.02),361.,(1.036,1.023),(1.,.767,.591))
    lamp(s,'Sky bounce',(1.491,-2.814,1.774),(.1,.01,1.),181.,1.741,(.747,.827,1.))
    lamp(s,'Ceiling bounce',(.621,1.28,2.27),(.0,0,1.042),177.,1.151,(1.,.783,.481))


class Clinic:
    def __init__(self,shot,work,preview=False,*,instrument=None):
        import tailor
        self.s,self.cam=studio(False,shot)
        dispensary(self.s)
        self.players=Troupe(self.s,work,preview)
        desk=Desk(self.s)
        for who in ['Senior','Lead']:
            t=consultation(work,who)
            desk.chair(t.world[0,:3,3],np.arctan2(t.world[0,1,0],t.world[0,0,0]))
            if who=='Senior':
                old=tailor.STYLE[who]
                tailor.STYLE[who]=('f2f7ff','a2c4d7',*old[2:-1],'ece6ce')
                try:
                    doctor=self.players.add(t,detail=.728)
                    # The doctor wears a lab coat over blue poplin. Leave the
                    # business suit's gold wristwatch off the exam sleeve.
                    for ob in doctor.rig.children_recursive:
                        if ob.name.startswith("Watch"):ob.hide_render=True
                finally:tailor.STYLE[who]=old
                scope=stethoscope() if instrument is None else instrument.create()
                self.drivers=[(chart(),t.report),(scope,t.scope)]
                self.paper=t.report[:,:3,3]
            else:
                self.players.add(t,detail=.951)
                self.hero=t.world_at('Skull',1)
        from seating import tread
        for actor in self.players.actors.values():tread(actor)
        self.s['glow']=.893

    def goto(self,i,u):
        self.players.pose(i)
        for ob,m in self.drivers:ob.matrix_world=Matrix(m[i-1].tolist())
        if 25<=i<=45:
            v=(i-25)/20
            pos=self.paper[i-1]
            point_camera(self.cam,pos+[-.136,-.847+.038*v,.047],pos,41.1+1.6*v,4.81,pos)
        elif 46<=i<=73:
            j=(i-46)/27
            pos=self.hero[i-1]
            point_camera(self.cam,(-.527,-1.306,1.232),pos+[-.117,.0,-.039],62.3+2.97*j,3.17,pos)
        else:
            point_camera(self.cam,(.104,-2.917,1.399),(0.,.073,1.035),47.3,5.58,(.12,-.036,1.09))

    def close(self):self.players.close()
