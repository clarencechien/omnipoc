"""Second and last chorus. Accelerate into the jump, then linger on the toast."""
from math import pi,tau
import numpy as np
from joints import vec,xr,yr,zr,point,rigid,mul,T,frame,unit,aim,angle,length,triangle,lowpass
from bones import side
from players import Performance,cross,sweep,pulse,track,blink,deg
from gestures import hang,number_one
from celebrate import pinch_grip,applaud


def reprise(w,name):
    # The same five original handle locks, now approaching the beat from
    # half-extension. The audible kan-pai starts at frame three.
    path=[(0.,.208),(.083,.325),(.129,.404),(.168,.453),(.463,.571),
          (.647,.672),(.849,.813),(1.,.903)]
    t=Performance(w,'28a',name,'11',path,keep=True)
    k=t.index
    u=t.u
    shout=pulse(u,.009,.089,.242,.31)
    laugh=pulse(u,.356+.021*k,.613+.021*k,.748,.943)
    lead=name=='Lead'
    owner=name=='Host'
    t.head((2.38+3.87*np.sin(t.phase))*(1. if lead else .429),
           3.1+5.19*shout+5.73*laugh*(1. if lead else .614),2.3*np.sin(t.phase),.756 if not lead else .491)
    t.acting(press=.015,smile=.671+.247*shout+.188*laugh,cheek=.391+.278*laugh+.145*shout,
             look_up=t.controls['look_up']+.089*shout,look_x=t.controls['look_x']*.963,
             jaw=.22+.341*shout+.24*laugh+.114*np.sin(k+u*31),round=.08+.12*shout,
             brows=.211+.271*shout+.053*np.sin(t.phase),asym=.18*np.sin(t.phase),
             blink=np.maximum(blink(u,.26+.049*k,.713+.059*k,width=.024),
                              laugh*(.421 if lead else .829)),wide=.079*shout)
    t.vocal=(.962 if lead else (.64 if not owner else .386))
    return t


def parabola(t,who):
    """Centred vertical ballistic arc with two short ramps for knees and ankles.

    t is shot time. Return ascent and load in metres, the silhouette and
    the velocity break entering the crouch. Preserve shoe positions at rest.
    """
    x=t.t
    start=1.638+{'Lead':0.,'Junior':.094,'Senior':.161}[who]
    span={'Lead':.472,'Junior':.374,'Senior':.271}[who]
    # The last few seconds of the cheer slow down at the top of the arc.
    q=(x-start)/span
    local=np.where(q<.21,q,np.where(q<2.03,.21+(q-.21)*.319,.79058+q-2.03))
    inside=np.clip(local,0.,1.)
    air=4*inside*(1.-inside)
    height=air*9.81*span*span/8
    # Anticipation before launch and weight uptake at landing.
    land=start+span*2.23942
    load=pulse(x,start-.539,start-.237,start-.179,start)
    load+=pulse(x,land,land+.127,land+.183,land+.631)
    return height,air,load,land


def lower_body(t,air,anc):
    """Two-link leg IK. Anchor the feet through launch and touchdown."""
    for sign in (-1,1):
        tag=side(sign)
        thigh,shin,shoe=[k+tag for k in ('Thigh','Shin','Foot')]
        p=t.joint(thigh)
        bias=(.118 if sign==1 else .065)*(.58 if t.who=="Senior" else 1.)
        target=anc[tag]+vec(.046*sign*air,.117*air+bias*air,.049*air+bias*air)
        knee,end=triangle(p,target,t.L(thigh),t.L(shin),[.21*sign,-1.,.09],straight=.99991,flex=.111)
        r=aim(t.bone(thigh),knee-p)
        t.place(thigh,r)
        t.place(shin,aim(mul(r,t.bone(shin)),end-knee)@r)
        t.place(shoe,xr(air*.392)@yr(air*sign*.16)@t.R[shoe])
        if 'Toe'+tag in t.parents:t.place('Toe'+tag,t.R[shoe])


def jump(w,name):
    if name=='Host':
        t=Performance(w,'21',name,'11',lambda u:.049+.83*u)
        t.head(9.+6.*np.sin(t.phase),2.+6.9*np.sin(t.phase*2),-3.76,.642)
        t.acting(blink=blink(t.u,.078,.324,.567,.93,width=.016),smile=.78+.163*np.sin(t.phase)**2,
                 cheek=.51+.219*np.sin(t.phase)**2,press=0.,jaw=.284+.184*np.cos(t.phase*3))
        t.vocal=.493
        return t
    t=Performance(w,'21',name,'28d',lambda u:.017+.139*u)
    u=t.u
    ix=('Junior','Lead','Senior','Bob','Pony').index(name)
    back=ix<3
    s=(-1,-1,1,-1,1)[ix]
    x,y,yaw=[(-.846,.871,12.6),(-.028,1.01,-3.17),(.838,.889,-14.),
             (-.882,-.688,138.1),(.862,-.739,-139.3)][ix]
    rising=track([(0.,.011),(.097,.46),(.143,.317),(.189,1.),(.302,.947),(.354,.767),
                  (.413,.883),(.483,.472),(.559,.716),(.631,.421),(.711,.973),(.829,.676),(.946,.864),(1.,.482)],u-.009*ix)
    rising=lowpass(rising,11)
    cheer=pulse(u,.073,.178,.346,.477)+pulse(u,.623,.743,.892,1.143)
    jump,air,crouch,land=parabola(t,name) if back else (0.*u,0.*u,0.*u,0.)
    anc={side(a):t.at('Foot'+side(a)) for a in (-1,1)}
    t.locate(vec(x,y,jump),yaw)
    n=t.t
    t.sway(-s*7.71*cheer+3.8*np.sin(t.phase),3.6+11.*crouch-8.1*rising-6.1*air,
           s*(3.5-6.37*rising)-3.341*np.cos(t.phase),vec(.022*np.sin(t.phase),.023*crouch,-.113*crouch))
    lower_body(t,lowpass(air**1.51,2),anc)
    t.head(-s*(14.1*(ix!=1)+3.7*np.sin(t.phase))+(11.4*np.sin(n*2.3) if ix==1 else 0.),
            1.3+6.51*air+4.6*cheer+2.16*np.cos(t.phase*1.8),-4.1*s+3.7*np.cos(t.phase),.166)
    t.acting(press=.0,smile=.64+.262*cheer+.096*air,cheek=.39+.326*cheer+.109*air,
             jaw=.351+.321*cheer+.143*np.sin(n*13.3+ix),round=.049+.215*(1.-cheer),
             blink=np.maximum(blink(u,.113+.011*ix,.325+.018*ix,.574+.013*ix,.881+.02*ix,width=.014),
                              .374*air+.264*cheer),brows=.139+.436*cheer+.077*np.cos(t.phase),
             look_up=.143+.173*air,look_x=-s*.146+.18*np.cos(t.phase),asym=.217*np.cos(t.phase))
    tag=side(s)
    clavicle=yr(-s*.293*rising)@zr(-s*.179*rising)
    sh=t.at('Arm'+tag)
    # Bring the stein upwards away from the face. A slight global tilt
    # follows the arc, keeping the crown of foam over the glass.
    reach=vec(s*(.064+.151*rising+.028*np.cos(t.phase)),-.319+.171*rising,
              -.173+(.501 if back else .473)*rising+.032*np.sin(t.phase*1.89))
    orientation=zr(deg(s*(3.+13.*rising)))@yr(deg(s*(1.738+7.161*rising)))@xr(deg(-4.*air))
    pole=vec(s*(.62+.098*rising),.189+.636*rising,-.742+1.39*rising)
    pinch_grip(t,s,sh+reach,orientation,pole,33.,clavicle,-s*16.84*rising)
    # Empty hand folds into a second fist under the elbow.
    sh=t.at('Arm'+side(-s))
    dst=sh+vec(-s*(.083+.037*np.sin(t.phase)),-.251+.074*rising,-.211+.237*rising+.054*np.sin(t.phase*1.46))
    pinch_grip(t,-s,dst,yr(deg(-s*28.))@xr(deg(-32.+13*rising)),[-s*.72,.324,-.76],28.)
    t.props.pop(side(-s))
    t.vocal=.949 if ix==1 else .797
    return t


def till(w,name):
    """Read down the slip, do a double take, then point to yourself."""
    from gestures import sheet_grip
    t=Performance(w,'29a',name,'28d',lambda u:.03+.236*u)
    u=t.u
    snap=pulse(u,.322,.391,.464,.576)
    read=sweep(u,.207,.392)
    lifted=sweep(u,.031,.234)
    cheer=sweep(u,.477,.703)
    laugh=cheer*(.54+.46*np.cos(t.t*10.41+t.index))
    if name=='Host':
        t.locate((-1.626,.519,0.),43.1)
        t.sway(-3.1+7.113*lifted+1.11*np.cos(t.phase),2.915+3.14*lifted-4.1*cheer,
               -3.84*lifted+1.937*cheer)
        t.head(16.7-6.47*lifted+14.847*cheer,-4.1-6.39*(read-cheer)+2.164*np.sin(t.phase*2.6),
               -3.41+1.612*np.cos(t.phase),.134)
        t.acting(press=.018,smile=.391+.254*lifted+.284*cheer,cheek=.28+.431*cheer,
                 blink=np.maximum(blink(u,.041,.266,.497,.777,.937,width=.016),.491*cheer),
                 jaw=.188+.138*np.sin(t.phase*3.9)+.284*cheer,brows=.13+.332*lifted-.193*cheer,
                 round=.081,look_x=.217+.221*lifted,look_up=-.241+.178*lifted,asym=.129)
        hand=vec(.317+.081*lifted,-.372-.064*lifted,1.251+.155*lifted+.025*np.cos(t.phase*1.42))
        rot=zr(deg(-26.8+2.*lifted+2.13*np.cos(t.phase)))@xr(deg(2.113*np.sin(t.phase)))
        h=sheet_grip(t,1,hand,T(t.world[:,:3,:3])@rot,pole=[.06,1.1,-.21],
                     twirl=-13.7*lifted,shoulder=yr(-.19*lifted)@zr(-.178*lifted))
        t.receipt=rigid(rot,point(t.world,h)+mul(rot,[.112,0.,.054]))
        target=vec(-.23+.043*lifted,-.369-.033*cheer,1.086+.047*lifted+.027*np.cos(t.phase))
        t.solve_arm(-1,target,pole=[-.71,.441,-.452],roll=37.,direction=[.23,-.93,-.05],open_hand=True)
    elif name=='Lead':
        t.locate((-.116,.268,0.),-58.)
        down=read-sweep(u,.391,.541)
        me=pulse(u,.41,.529,.651,.883)
        echo=track([(0.,.0),(.391,0.),(.491,1.),(.554,.762),(.629,.988),(.839,.46),(1.,.31)],u)
        t.sway(4.326-10.75*lifted+18.818*echo,4.1+12.749*down-22.123*echo-3.473*laugh,
               -3.53*lifted+7.132*echo+1.232*np.cos(t.phase))
        t.head(-8.784-12.362*lifted+19.*cheer,-4.274-21.47*down+9.79*cheer+4.131*laugh,
               4.246*down-7.217*me+2.271*np.cos(t.phase),.149)
        t.acting(press=0.,smile=.291-.202*read+.827*cheer,cheek=.163+.49*cheer+.13*laugh,
                 jaw=.108+.513*snap+.481*cheer+.138*cheer*np.sin(t.phase*5.13),
                 wide=.821*snap+.16*down,brows=.152+.638*snap+.184*laugh,round=.098+.689*snap,
                 blink=np.maximum(blink(u,.143,.309,.519,.774,.95,width=.015),.673*cheer),
                 look_x=-.147-.213*lifted+.29*cheer,look_up=-.08-.436*down+.216*me,asym=.177*np.cos(t.phase))
        arm=t.at('Arm.R')
        chest=t.at('Chest',1)
        here=cross(arm+vec(-.074,-.09,-.416),chest+vec(-.198,-.288,-.049+.063*np.sin(t.phase)),me)
        here[:,1]-=.13*np.sin(me*pi)
        axis=unit(vec(.134+.846*me,-.893+1.27*me,-.41+.419*me))
        number_one(t,-1,here,axis,me,[-.719,.223,-.633],17.1*me,12.5*me)
        sh=t.at('Arm.L')
        palm=sh+vec(.051-.073*me,-.177+.056*me,-.383+.116*me+.019*cheer*np.sin(t.phase))
        t.solve_arm(1,palm,roll=-5.,direction=[-.426,-.179,-.881],pole=[.662,.46,-.634],bend=5.1)
        t.vocal=.893
    else:
        k=('Junior','Bob','Pony').index(name)
        t.locate((.611+.636*k,.651-.148*k,0.),-32.-11.*k)
        delay=.014+.041*k
        t.sway(4.922*np.sin(t.phase)-6.52*read,3.361+6.*snap-7.1*cheer+3.416*laugh,
               4.13*np.cos(t.phase))
        t.head(-13.-4.063*np.sin(t.phase),2.3-15.711*snap+6.321*cheer+4.188*laugh,
               4.736*np.cos(t.phase*1.12),.221)
        t.acting(press=.03,smile=.41+.29*lifted+.286*cheer,cheek=.224+.452*cheer,
                 blink=np.maximum(blink(u,.056+delay,.371+delay,.701+delay,.901+delay,width=.014),.58*laugh),
                 jaw=.212+.436*cheer+.103*np.cos(t.phase*3.),wide=.286*snap,brows=.081+.314*lifted,
                 look_x=-.26-.116*snap,look_up=-.21*snap+.101*cheer,round=.087+.298*snap,
                 asym=.177*np.cos(t.phase))
        applaud(t,sweep(u,.31+delay,.486+delay),2.09+.173*k,.719*k)
        t.vocal=.53
    return t
