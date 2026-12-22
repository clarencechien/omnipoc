"""Retarget paths by support points and limb lengths rather than translating a standing rig."""
import numpy as np
from players import Performance, cross, sweep, track, pulse, deg, blink, ortho, retime
from joints import T,rigid,mul,point,length,vec,unit,xr,yr,zr,aim,triangle,frame,around,lowpass,angle
from bones import side
from handpose import Hand


def walk(w,shot,who,action=None):
    donor=Performance(w,shot,'Lead','30b',action)
    if who=='Lead':return donor
    t=Performance(w,shot,who,'28d',lambda u:.014+.019*u)
    t.walk=True
    t.toast=False
    scale=sum(t.L(k) for k in ('Thigh.R','Shin.R'))/sum(donor.L(k) for k in ('Thigh.R','Shin.R'))
    t.world=donor.world.copy()
    t.world[:,:2,3]*=scale
    dz=t.rest['Foot.R'][0,2]
    dz0=donor.rest['Foot.R'][0,2]
    pelvis=donor.at('Pelvis')*scale+vec(0.,0.,dz-scale*dz0)
    t.place('Pelvis',donor.R['Pelvis'],pelvis)
    for k in t.parents:
        if k=='Pelvis':continue
        if k.startswith(('Thigh','Shin','Foot')):continue
        # Preserve the distinct shoulder widths but share the phase of the pendulum swing.
        t.place(k,donor.R[k])
    for sign in [-1,1]:
        thigh,shin,shoe=[k+side(sign) for k in ('Thigh','Shin','Foot')]
        target=donor.at(shoe)*scale+vec(0.,0.,dz-scale*dz0)
        root=t.joint(thigh)
        delta=root[:,0]-donor.at(thigh)[:,0]*scale
        target[:,0]+=np.median(delta)
        knee,end=triangle(root,target,t.L(thigh),t.L(shin),np.array([sign*.081,-1.,.012]),straight=.99994)
        a=aim(t.bone(thigh),knee-root)
        t.place(thigh,a)
        t.place(shin,aim(mul(a,t.bone(shin)),end-knee)@a)
        t.place(shoe,donor.R[shoe])
    return t


def travel(t,start,heading=90.):
    diff=t.world[:,0,3]-t.world[0,0,3]
    t.locate(np.asarray(start)+mul(zr(deg(heading)),vec(0.,-diff,0.)),heading)
    return t


def support(t,origin,orientation,width=.331):
    """Balance a parcel with both palms turned up. Do not scale the fingers."""
    for s in (-1,1):
        h=Hand(t.who,s,'carry',t.F).perform(gesture=True)
        # Pad side is -s*X in glove space. Elevate the thumb around the file edge.
        x=unit(np.array([-s*.452,-.892,-.057]))
        B=frame(-x,np.array([s*.82,-.56,-.045]))
        wrist=origin+mul(orientation,np.array([s*(width*.5+.018),.097,-.026]))
        for d in range(1,5):
            a=h.paths[:,d,0]
            for j,segment in enumerate(np.diff(h.p[d],axis=0)):
                bend=(.091,.027,-.008)[j]+.026*np.sin(3*t.phase+d)
                ray=unit(vec(-s*bend,-1.,(2.5-d)*.065))
                a=a+ray*length(segment)
                h.paths[:,d,j+1]=a
        fingers={k:orientation@B@v for k,v in h.rotations().items()}
        t.solve_arm(s,wrist,hand_map=fingers,palm=fingers['Wrist'+side(s)],twirl=s*6.24,
                    pole=[s*.551,.106,-.928])
    # Take the midpoint between the driven knuckles, preserving the authored tilt.
    pad=.5*(t.at('Finger.3.1.L',1)+t.at('Finger.3.1.R',1))
    delta=mul(T(orientation),pad-origin)
    base=origin+mul(orientation,vec(delta[:,0],delta[:,1]+.014,delta[:,2]+.0092))
    t.stack=t.world@rigid(orientation,base)


def steady(work,shot='06',who='Lead'):
    t=walk(work,shot,who,lambda u:.021+.871*u)
    u=t.u
    recover=sweep(u,.463,.718)
    strain=1.-recover
    wobble=pulse(u,.047,.219,.383,.487)
    w=np.sin(t.phase*3.06)*wobble
    lean=8.1*strain+2.57*w
    t.sway(1.4*np.sin(t.phase*1.23),lean,-5.*w+1.32*np.cos(t.phase*2))
    t.head(-14.-17.3*recover-6.42*w,-8.5*strain+4.42*recover+3.*w,-5.3*w+3.5*recover,.114)
    t.acting(smile=.076+.636*recover,cheek=.118+.446*recover,
             round=.334*strain+.217*wobble,jaw=.192+.22*wobble+.067*np.sin(4*t.phase),
             brows=-.31*strain+.853*wobble+.183*recover,wide=.511*wobble+.03,
             blink=blink(u,.137,.417,.615,.912,width=.02),look_x=-.112-.264*recover-.15*w,
             look_up=-.315*strain+.271*recover-.13*w,press=.176*strain,asym=.101+.184*recover)
    z=t.at('Pelvis')[:,2]
    origin=vec(.026*w,-.304-.088*strain-.019*wobble,z+.218+.038*strain+.026*w)
    rotation=zr(deg(3.3*np.sin(1.76*t.phase)))@xr(deg(-5.62-2.41*w))@yr(deg(7.1*w+1.47*np.cos(t.phase*3)))
    support(t,origin,rotation)
    if shot=="06":t.vocal=.71+.164*recover
    return t


def homeward(w,name):
    """Stagger both footfalls and eye lines after the group leaves the restaurant."""
    j=('Junior','Pony','Lead','Senior','Bob').index(name)
    phase=(.017,.166,.094,.296,.396)[j]
    rate=(.486,.509,.48,.478,.511)[j]
    t=walk(w,'30a',name,lambda u:phase+rate*u)
    u=t.u
    start=[(-.011,1.312,.008),(.525,.591,.01),(1.071,.013,.011),
           (.867,-.77,.008),(2.291,-.82,.013)][j]
    heading=(-155.1,-152.3,-148.7,-155.7,-154.9)[j]
    travel(t,start,heading)
    lift=pulse(u,-.119,.371,.554,1.113)
    smile=sweep(u,.126,.569)
    home=name=='Lead'
    tail=name=='Bob'
    backward=1. if tail else (-.44 if home else .37)
    look=lift*backward
    t.sway(look*19.1,2.17-3.28*smile,2.1*np.sin(t.phase)+2.*look)
    t.head(look*46.9+(9.,-8.,8.,14.,5.)[j],1.751+4.2*smile+2.4*np.cos(t.phase),
           5.234*look-2.81*np.sin(t.phase),.221)
    t.acting(press=.019,jaw=.232+.157*np.sin(t.t*8.16+j)+.163*smile,smile=.562+.284*smile,
             blink=blink(u,.061+.049*j,.631+.067*j,width=.034),cheek=.349+.181*smile,
             brows=.181+.139*np.cos(t.phase),round=.135+.061*np.cos(t.phase),asym=.111*np.sin(t.phase),
             look_x=.09+.314*look,look_up=.111*smile-.084*np.cos(t.phase))
    if tail:
        a=.68+.32*np.cos(t.t*11.41)
        sh=t.at('Arm.L')
        here=sh+vec(.131+.079*a,-.204-.047*np.cos(t.phase),.197+.04*np.sin(t.phase*1.31))
        t.solve_arm(1,here,amount=.532+.468*lift,open_hand=True,
                    direction=vec(-.327+.846*a,-.127,.939),roll=32.+13.*a,pole=[.616,.29,-.608],
                    twirl=-25.*lift,arc=.167,shoulder=yr(-.188*lift))
    return t
