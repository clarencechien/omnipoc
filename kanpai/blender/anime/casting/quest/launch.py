"""The working day. Shared props for the morning, brainstorm and wrap-up."""
from stage import *
from players import Troupe
from workplace import Desk,pad,plant,studio,windows,Archive
from companion import Lantern,laptop,pose_between
from joints import point,mul,rigid,T,frame
import workday


def day(s):
    windows(False,depth=3.61,n=10,pitch=1.61,base=.423)
    lamp(s,'Morning light',(-2.117,1.673,2.581),(.131,.022,.91),327.,(1.581,.912),(1.,.776,.492))
    lamp(s,'Bounce | west wall',(1.463,-2.814,2.341),(.277,.471,1.271),164.,2.45,(1.,.836,.711))
    lamp(s,'Blue sky',(-2.139,-1.893,2.901),(.422,.527,1.713),121.,(1.237,2.251),(.692,.837,1.))
    lamp(s,'Rim | east',(2.107,2.522,2.837),(-.041,-.467,1.422),218.,1.528,(1.,.772,.471))
    s['glow']=.871


def board(center=(0.,1.821,1.394),wide=False):
    x,y,z=center
    root=blank('Ideas on wheels',loc=center)
    p=Parts()
    metal=mat('Satin anodized edge','acb4b4',.237,.416,metal=.64)
    dark=mat('Wheels','29353d',.413)
    white=surface('Enamel board','f5eedf',.32,coat=.314,scale=58,amp=.00014,strength=.075)
    ink=mat('Dry erase | Petrol','086772',.52)
    red=mat('Dry erase | Cinnabar','be3724',.512)
    blue=mat('Dry erase | Indigo','214778',.523)
    W=3.926 if wide else 2.872
    pad(p,metal,(0.,.034,0.),(W,1.376,.077),.061,.014,xr(pi/2))
    pad(p,white,(0.,.002,0.),(W-.054,1.318,.024),.038,.008,xr(pi/2))
    for sign in [-1,1]:
        end=(W*.5+.037)*sign
        p.box(metal,(end,.02,-.512),(.057,.071,1.596))
        p.box(metal,(end,.0,-1.286),(.061,.583,.061))
        p.rod(dark,[end-.049,0.,.126],[end+.062,.0,.126],.049,17)
        for b in [-1,1]:
            p.rod(dark,[end-.023,.236*b,-1.344],[end+.023,.236*b,-1.344],.049,16)
    p.box(metal,(0.,-.067,-.681),(W-.131,.143,.022))
    for j,m in enumerate([blue,red,dark,ink]):
        x0=j*.183-.283
        p.rod(m,[x0-.066,-.058,-.655],[x0+.058,-.058,-.655],.0141,16)
        p.rod(white,[x0-.042,-.058,-.655],[x0+.038,-.058,-.655],.0146,16)
    p.box(blue,(.671,-.078,-.647),(.177,.057,.037))
    if not wide:
        label('作戦会議',blue,(-.834,-.014,.476),.263,parent=root)
        label('QUEST',ink,(.938,-.014,.471),.211,parent=root)
        for j,(x0,c) in enumerate([(-.96,red),(-.282,blue),(.47,ink),(1.016,red)]):
            a=np.linspace(0.,tau,68)
            p.cord(c,vec(x0+.187*np.cos(a),-.0148,.131+.122*np.sin(a+.031*j)+.013*np.cos(3*a)),.0053,6,axis=(0.,1.,0.))
            for i in range(2+(j%2)):
                p.box(c,(x0-.023*i,-.0143,-.086-i*.074),(.317-.053*i,.0027,.012))
            if j<3:
                l=x0+.237
                r=[-.525,.232,.791][j]
                p.cord(c,[[l,-.014,.142],[r,-.014,.137],[r-.05,-.014,.161]],.0062,7,axis=(0,1,0))
    p.bake('Whiteboard',root)
    return root


def badge_path(t):
    return t.pass_path(t.badge) if hasattr(t,'pass_path') else t.badge


def badge_height(u,rigid=False):
    if rigid:return float(u<40.5/116.)
    return 1.-ease(u,.293,.347)


def pass_card():
    root=blank('Office badge')
    p=Parts()
    charcoal=mat('Ink | dark indigo','132940',.471)
    white=mat('Security stock','fffff2',.415)
    teal=mat('Security band','107c87',.427)
    steel=mat('Badge | clip','b2b1ab',.193,.371,metal=.623)
    pad(p,teal,(0,0,0),(.121,.087,.004),.009,.0017,xr(pi/2))
    pad(p,white,(0,-.0027,-.003),(.112,.068,.00092),.005,.00034,xr(pi/2))
    p.box(steel,(-.026,.001,.047),(.033,.011,.022))
    label('社員証',charcoal,(.012,-.0039,.012),.034,parent=root)
    p.box(teal,(-.029,-.0039,-.006),(.026,.001,.036))
    p.oval(white,(-.029,-.0046,-.003),(.0076,.0006,.0085))
    p.oval(white,(-.029,-.0046,-.019),(.011,.0006,.0055))
    for j in range(2):p.box(charcoal,(.014,-.0037,-.009-.009*j),(.046-.013*j,.00041,.0021))
    p.bake('Staff pass',root)
    return root


class Badge:
    def __init__(self,shot,w,preview=False):
        s,self.cam=studio(False,shot)
        self.s=s
        day(s)
        board((-.697,1.593,1.394))
        desk=Desk(s)
        desk.chair((-.813,-.429,0.),.827)
        desk.table((-.011,-.923,0.),3.161,.728)
        desk.table((2.342,2.447,0.),2.366,.719)
        plant((2.183,2.41,.745),.828,78)
        plant((-2.617,1.961,0.),1.638,17)
        laptop((.066,-.781,.739),.036)
        self.players=Troupe(s,w,preview)
        self.lead=t=workday.lead_in(w)
        actor=self.players.add(t,detail=.883)
        turn_cuff(actor,t.roll)
        self.badge=pass_card()
        self.path=badge_path(t)
        for name in ('Junior','Pony'):
            self.players.add(workday.partner(w,name),detail=.667)
    def goto(self,i,u):
        self.players.pose(i)
        t=self.lead
        cam=self.cam
        self.badge.matrix_world=Matrix(self.path[i-1].tolist())
        amount=badge_height(u,hasattr(t,"stationery"))
        for o in self.badge.children:o.hide_render=amount<.002
        self.badge.scale.z=max(.001,amount)
        face=t.world_at('Skull',1)[i-1]
        if i<39:
            v=(i-1)/37.
            focus=t.badge[i-1,:3,3]
            point_camera(cam,(1.181,-1.759+.39*v,1.445),[1.295,-.114,1.399-.116*v],
                         62.1+4.36*v,5.719,lerp(face,focus,ease(v,.061,.41)))
        elif i<76:
            v=(i-39)/36.
            point_camera(cam,(1.412,-1.724+.188*v,1.266),[1.282,-.224,1.207],66.92,5.87,t.dial[i-1])
        else:
            v=(i-76)/41.
            point_camera(cam,(-.154-.55*v,-3.497,1.524),[-.34-.282*v,.76,1.285],36.55+6*v,7.,face)
    def close(self):self.players.close()


def kettle():
    root=blank('Black enamel kettle')
    p=Parts()
    ink=mat('Pour over | satin black','212230',.269,.456,metal=.379,coat=.237)
    sheet=mat('Kettle lip','a1b6bc',.185,.52,metal=.753)
    wood_=wood('Gooseneck grip','471913','ba632e',(64,58,.7),.312)
    p.lathe(wood_,[(-.089,.0125),(-.084,.0134),(-.065,.012),(.065,.012),(.081,.0137),(.089,.0125)],n=23)
    for s in (-1,1):
        p.cord(ink,[[0.,0.,s*.071],[.016,-.002,s*.079],[.046,-.016,s*.074],[.079,-.038,s*.047]],.0082,12)
    p.local((.119,-.057,0.))
    p.lathe(ink,[(-.096,.055),(-.094,.068),(-.088,.073),(-.071,.073),(.026,.068),(.063,.056),(.067,.052)],n=66)
    p.lathe(sheet,[(.065,.052),(.068,.055),(.069,.054)],n=49)
    p.lathe(ink,[(.069,.052),(.071,.054),(.077,.039),(.078,.01),(.089,.0094)],n=62)
    p.oval(wood_,[0.,0.,.093],[.018,.018,.011],22,11)
    p.ring(sheet,[0,0,-.086],.072,.00136)
    # Tangents at both ends of the curved gooseneck.
    p.local()
    control=np.array([[.142,-.104,-.047],[.171,-.173,-.062],[.151,-.122,.106],[.176,-.187,.08]])
    q=np.linspace(0,1,36)
    v=np.stack(((1-q)**3,3*(1-q)**2*q,3*(1-q)*q*q,q**3),1)@control
    p.cord(ink,v,.0063+.0081*(1.-q)**2,16,axis=(1,0,0))
    p.rod(sheet,v[-3],v[-1],.0069,12)
    p.bake('Coffee | gooseneck',root)
    return root


def cafe(s):
    from glassware import crystal
    p=Parts()
    chalk=mat('Fluted porcelain','f4ebe0',.22,.46,coat=.537)
    gold=mat('Coffee | copper','dd8642',.209,.52,metal=.712)
    brown=surface('Colombian roast','401909',.218,coat=.61,scale=149,amp=.00147,strength=.276)
    paper=mat('Paper filter','edc898',.537)
    clear=crystal('Coffee pot','f2fdff',.054,.554)
    copper=surface('Café tin','9f573b',.243,metal=.673,coat=.391,scale=114.)
    black=mat('Bakelite','15151c',.248)
    wood_=wood('Counter | oak','714028','d8925f',(.97,139.,6.2),.282)
    p.box(wood_,(.476,.408,.893),(2.571,.451,.059))
    p.box(black,(.476,.395,.843),(2.46,.356,.048))
    for x in [-.701,1.639]:
        for y in [.292,.54]:
            p.box(black,(x,y,.418),(.041,.041,.836))
    p.bake('Office cafe',edge=.0037)
    place=np.array([-.193,.553,.9225])
    root=blank('Coffee station',loc=place)
    p.lathe(clear,[(0,.049),(.003,.064),(.024,.073),(.061,.064),(.101,.045),(.131,.042),(.141,.047)],n=63)
    p.lathe(black,[(.094,.049),(.101,.049),(.111,.046),(.123,.046)],n=47)
    p.cord(black,[[.039,0,.109],[.103,0,.125],[.116,0,.113],[.109,0,.048],[.102,0,.041],[.063,0,.042]],.0093,11,axis=(0,1,0))
    p.lathe(chalk,[(.138,.062),(.139,.069),(.144,.069),(.147,.027),(.156,.023),(.239,.077),
                   (.241,.076),(.239,.071),(.153,.018)],n=69,cap=False)
    p.ring(gold,[0.,0.,.241],.075,.00134,66)
    for j in range(26):
        a=j*tau/26
        p.rod(chalk,[.027*cos(a),.027*sin(a),.161],[.071*cos(a+.179),.071*sin(a+.179),.229],[.0023,.0042])
    p.lathe(paper,[(.16,.018),(.25,.074),(.25,.072),(.16,.016)],n=52,cap=False)
    p.lathe(brown,[(.173,.028),(.22,.055),(.222,.052)],n=53)
    p.ring(gold,[0.,0.,.221],.053,.00098,48)
    p.bake('Pour over | dripper',root)
    liquid=blank('Rising brew',root)
    p.lathe(brown,[(.003,.048),(.009,.059),(.029,.067),(.058,.062),(.069,.056)],n=54)
    p.bake('Coffee level',liquid)
    for j,(x,h) in enumerate([(.073,.19),(.206,.164),(.587,.222)]):
        p.local((x,.474,.926))
        p.lathe(copper if j!=1 else chalk,[(0.,.049),(.009,.061),(h,.061),(h+.005,.049)],n=38)
        p.lathe(black,[(h+.004,.055),(h+.013,.061),(h+.021,.059)],n=41)
        p.ring(gold,[0.,0.,h*.741],.06,.0023)
        label(('BLEND','MILK','DECAF')[j],black,(x,.411,.924+h*.46),.042,serif=True)
    p.bake('Tins')
    plant((.944,.388,.931),.781,439)
    plant((1.436,.388,.931),1.037,112,'9b5945')
    return place+np.array([0.,0.,.221]),liquid


class Break:
    def __init__(self,shot,w,preview=False):
        from counter import Stream
        s,self.cam=studio(False,shot)
        self.s=s
        day(s)
        self.players=Troupe(s,w,preview)
        self.hero=h=workday.coffee(w)
        self.clerk=t=workday.hurry(w)
        self.players.add(h,drinks=False,detail=.897)
        self.players.add(t,detail=.683)
        self.kettle=kettle()
        self.drip=Stream('e5f5ff',.343,'Water')
        self.end,self.coffee=cafe(s)
        self.stack=Archive(9)
        desk=Desk(s)
        desk.chair((-1.471,1.094,0.),.371)
        desk.table((-1.862,1.838,0.),2.541,.81)
        laptop((-1.511,1.828,.738),2.749)
    def goto(self,i,u):
        self.players.pose(i)
        h=self.hero
        n=h.t[i-1]
        self.stack.pose(self.clerk.stack[i-1],n,1.1)
        self.kettle.matrix_world=Matrix(h.pot[i-1].tolist())
        spout=h.nozzle[i-1]
        dest=self.end+np.array([.017*cos(n*5.246),.017*sin(n*5.246),0.])
        self.drip.flow(n,spout,dest,np.array([.165,-.433,-.39]),.00371,.673,3.824)
        self.coffee.scale.z=.554+.351*ease(n,.889,4.263)
        if 67<=i<=93:
            point_camera(self.cam,(-.109,-.34,1.387),(-.239,.57,1.22),53.31+2.81*u,5.61,spout)
        else:
            cam=self.cam
            face=h.world_at('Skull',1)[i-1]
            focus=lerp(self.clerk.world_at('Skull',1)[i-1],face,ease(u,.071,.303))
            point_camera(cam,(.083+.29*u,-2.841,1.411),(-.126,.916,1.329),51.24+3.829*u,4.12,focus)
    def close(self):self.players.close()


class Notes:
    """A ragged wave of notes uncurls from the enamel and drifts down behind the cast."""
    def __init__(self):
        self.items=[]
        reds=[mat('Gum | '+x,x,.696) for x in ('d32d18','ed4230','ce321e','df4230','f25136')]
        pen=mat('Dry ink','762c25',.734)
        shine=mat('Pencil','f67257',.726)
        rng=np.random.default_rng(415)
        p=Parts()
        for column in range(15):
            group=column//3
            sign=1 if group<2 else -1
            offset=(.013,.047,.071,.03,0.)[group]
            x=(column-7)*.248
            for line in range(6):
                y=1.731
                z=1.914-line*.184
                r=blank('Card %02d x %02d' % (column,line))
                paper=reds[int(rng.integers(len(reds)))]
                # Tacked at the upper edge. The bottom lip catches the light.
                p.box(paper,(0.,0.,-.059),(.214,.001,.118))
                roll=rng.uniform(.071,.217)
                p.box(paper,(0.,-.022*sin(roll),-.118-.022*cos(roll)),(.214,.001,.045),xr(-roll))
                for k in range(rng.integers(1,4)):
                    length=rng.uniform(.047,.148)
                    p.box(pen if k==0 else shine,(-.079+length*.5,-.00072,-.041-.025*k),
                          (length,.00052,.0061 if k==0 else .0039))
                p.bake('Scarlet | note',r,flat=True)
                t0=offset+.116+.099*(column%3)+.036*abs(line-2)+rng.uniform(-.046,.017)
                self.items.append((r,x,y-rng.uniform(.006,.013),z,rng.uniform(-.071,.071),t0,
                                   rng.uniform(-1.69,1.69),rng.uniform(4.1,8.2),rng.uniform(.021,.146),sign))
        trim=mat('Blue magnet','137c88',.428)
        gold=mat('Brass inset','e29a32',.356,.549,metal=.43)
        for j in range(5):
            x=(j-2)*.741
            p.rod(trim,[x-.333,1.727,1.977],[x+.336,1.727,1.977],.006,8)
            p.oval(gold,[x-.313,1.721,1.977],[.021,.011,.021])
        p.bake('Progress bar')
    def goto(self,u):
        for r,x,y,z,start,when,speed,twirl,flutter,sign in self.items:
            t=max(0.,(u-when)*4.96)
            curl=ease(t,0.,.22)
            flight=max(0.,t-.127)
            drift=flight*(.136+.184*abs(speed))
            r.location=(x+sign*drift+.07*curl*sin(speed*5.6*t),
                        y-(.071+.41*flutter)*curl-.042*curl*sin(12.*t),
                        z-.044*curl-.5*min(4.2*flight,3.72)*flight+.048*curl*sin(9.11*t))
            r.rotation_euler=(-1.31*curl+twirl*flight,start+speed*flight,.154*curl*sin(t*9.))
            if r.location.z<.05:r.scale=(.001,.001,.001)
            else:r.scale=(1.,1.,1.)


WALL_LENS = ((.036,-3.634,1.563),(.033,1.434,1.433),38.57,8.45,(0.,1.231,1.391))


class Wall:
    def __init__(self,shot,w,preview=False):
        s,self.cam=studio(False,shot)
        self.s=s
        day(s)
        board((0.,1.75,1.394),True)
        self.notes=Notes()
        desk=Desk(s)
        desk.table((2.716,.415,0.),1.549,.783)
        desk.table((-2.561,.694,0.),1.071,.73)
        plant((-2.389,.839,.747),1.478,171,'156057')
        plant((2.427,.169,.74),.69,111,'cf6641')
        plant((2.159,1.96,0.),1.734,87,'429790')
        self.lamp=Lantern(s)
        self.players=Troupe(s,w,preview)
        for t in workday.team(w):
            self.players.add(t,detail=.701 if t.who=='Lead' else .523)
        self.shut=workday.blink(t.u,.063,.417,.729,width=.022)
        point_camera(self.cam,*WALL_LENS)
    def goto(self,i,u):
        self.players.pose(i)
        self.notes.goto(u)
        tm=(i-1)/25
        leap=workday.pulse(u,.388,.63,.774,.982)
        x=1.839-.073*sin(4.173*tm)-.107*leap
        self.lamp.place(np.array([x,.815+.061*cos(6.1*tm),1.652+.101*sin(5.1*tm)+.251*leap]),
                        -.637+.184*cos(4.71*tm),-.103+.093*cos(6.5*tm),.118*sin(tm*4.681)-.148*leap,
                        self.shut[i-1],tm,salute=leap)
    def close(self):self.players.close()
