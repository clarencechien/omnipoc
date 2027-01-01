"""Object-space gestures with phalange lengths from the six hands in Casting."""
import numpy as np
from joints import T,rigid,mul,point,length,vec,unit,xr,yr,zr,aim,triangle,frame,around,lowpass,angle
from bones import side
from handpose import Hand
from players import Performance, cross, sweep, track, pulse, deg, blink, ortho, retime


def pinch(t,s,tip,direction,opened=0.,roll=0.,pole=None,twirl=0.,shoulder=None,up=(0.,0.,1.),*,strand=False):
    """Contact the opposite faces of a thin sheet. Return its local pinch centre."""
    tag=side(s)
    n=t.F
    h=Hand(t.who,s,'pinch',n).perform(gesture=True)
    v=unit(np.broadcast_to(direction,(n,3)))
    B=frame(-v,up)@yr(deg(roll))
    k=h.unit
    spread=np.broadcast_to(opened,(n,))
    center=vec(-s*.054,-.104,.033)*k
    for d in (0,1):
        p0=h.p[d,0]
        L=length(np.diff(h.p[d],axis=0))
        if not d:
            tiplocal=vec(-s*(.062+.011*spread),-.104+.016*spread,.033+.011*spread)*k
            last=unit(vec(-s*(.268+.372*spread),-.926,-.276+.157*spread))
            lead=vec(-s*.38,.14,.832)
        else:
            tiplocal=vec(-s*(.046-.039*spread),-.104-.051*spread,.033+.011*spread)*k
            last=unit(vec(-s*(.836-.61*spread),.447-1.471*spread,.046))
            lead=vec(.646*s,-1.,.098)
        if strand:
            # Give the index joint room to unfold during the approach.
            # Grip a thread between the skin surfaces of the distal pads.
            if d:
                tiplocal[:,1] -= .011*np.sin(np.pi*spread)
            normal=np.array([s*.75,-.56,-.35])
            tiplocal+=normal*.0026*(1 if not d else -1)*(1.-spread)[:,None]
        joint=tiplocal-last*L[2]
        p1,p2=triangle(np.broadcast_to(p0,(n,3)),joint,L[0],L[1],lead,straight=.991,flex=.125)
        h.paths[:,d,1]=p1
        h.paths[:,d,2]=p2
        h.paths[:,d,3]=p2+last*L[2]
    for d in (2,3,4):
        start=h.paths[:,d,0]
        for j,L in enumerate(length(np.diff(h.p[d],axis=0))):
            a=np.array([.414,1.13,1.622])[j]+(d-2)*.178+.137*np.sin(t.phase*2.1+j)*.42
            b=a*(1-.653*spread)
            ray=unit(vec(-s*np.sin(b),-np.cos(b),.07*(2.1-d)))
            start=start+L*ray
            h.paths[:,d,j+1]=start
    hand={k:B@r for k,r in h.rotations().items()}
    target=tip-mul(B,center)
    t.solve_arm(s,target,palm=hand['Wrist'+tag],hand_map=hand,pole=pole,twirl=twirl,shoulder=shoulder)
    return t.at('Wrist'+tag)+mul(B,center),B


def hang(t,s,offset=0.,roll=0.,high=0.):
    sh=t.at('Arm'+side(s))
    wrist=sh+vec(s*.081+.014*np.sin(t.phase),-.069+offset+.011*np.cos(t.phase*.913),-.433+high+.007*np.cos(t.phase))
    t.solve_arm(s,wrist,direction=[-.246*s,-.16,-1.],roll=roll,pole=[.385*s,.791,-.715],bend=2.8)


def delegate(w):
    t=Performance(w,'07','Lead','19',lambda u:.331+.233*u)
    t.locate((-.403,.138,0.),52.)
    u=t.u
    lift=pulse(u,.047,.354,.574,.842)
    nod=pulse(u,.417,.482,.505,.642)
    smile=sweep(u,.164,.43)
    t.sway(3.45*lift,6.36*lift-2.7*sweep(u,.58,.731),2.28*lift-1.43*np.sin(t.phase))
    t.head(14+8*smile,1.01+12.7*smile-5.3*nod+1.61*np.sin(19*u),-5.1*lift,.184)
    t.acting(press=0.,brows=.111+.393*pulse(u,.031,.132,.386,.591)+.193*sweep(u,.78,.97),
             jaw=.126+.23*(.579+.421*np.sin(27*u))*smile+.196*nod,
             blink=blink(u,.152,.54,.884,width=.027),smile=.371+.418*smile,
             cheek=.219+.34*smile,look_x=.237+.08*np.sin(7*u),look_up=-.19+.39*sweep(u,.032,.124)+.042*np.sin(u*14),
             wide=.156*sweep(u,.696,.741),round=.176*nod,asym=.061+.134*np.sin(11*u))
    lap=t.at('Thigh.L')+vec(.059,-.162+.016*np.cos(t.phase),.099)
    t.solve_arm(1,lap,direction=[-.22,-.931,-.32],roll=-66,pole=[.72,.54,-.78])
    upper=t.at('Arm.R')
    target=upper+vec(.102+.068*lift,-.335-.171*lift,-.137+.297*lift+.013*np.sin(u*16))
    dest=vec(.137+.276*lift,-.937,.112+.357*lift)
    opened=.937*sweep(u,.504,.653)-.831*sweep(u,.768,.978)
    center,B=pinch(t,-1,target,dest,opened,-12+13*lift,[-.815,.308,-.716],16.23*lift,
                   yr(.163*lift)@zr(.192*lift))
    t.vocal=.819
    t.card=t.world@rigid(B@zr(-np.pi/2),center)
    return t


def pointing_pose(t,s,weight=1.,*,relaxed=False):
    """Return the local finger pose independently of wrist placement."""
    u=t.u
    h=Hand(t.who,s,'order',t.F).perform(gesture=True)
    w=np.broadcast_to(weight,(t.F,))
    # At the till and while checking the time, keep the thumb beside
    # the middle finger, with a softer bend at the last two joints.
    thumb_x=(.932,.92,.72) if relaxed else (.72,.51,.331)
    thumb_z=(.592,-.132,-.411) if relaxed else (.622,-.381,-.851)
    curl=(37.,97.,147.) if relaxed else (41.,105.,164.)
    for d in range(5):
        path=h.paths[:,d]
        before=np.diff(path.copy(),axis=1)
        for j,L in enumerate(length(np.diff(h.p[d],axis=0))):
            rest=unit(before[:,j])
            if d==0:
                fwd=unit(vec(-s*thumb_x[j],-.776,thumb_z[j]))
            elif d==1:
                a=deg((2.,6.,11.)[j]+2.56*np.sin(19*u+j))
                fwd=unit(vec(-s*np.sin(a),-np.cos(a),.034+.041*np.sin(t.phase)))
            else:
                a=deg(curl[j]+(d-2)*4.316+2.61*np.sin(9*u+.47*j))
                fwd=unit(vec(-s*np.sin(a),-np.cos(a),.093*(2.67-d)))
            if d<2:ray=unit(cross(rest,fwd,w))
            else:
                base=np.arctan2(-s*rest[:,0],-rest[:,1])
                bend=base+(a-base)*w
                ray=unit(vec(-s*np.sin(bend),-np.cos(bend),rest[:,2]*(1.-w)+w*fwd[:,2]))
            path[:,j+1]=path[:,j]+L*ray
    return h.rotations()


def number_one(t,s,reach,dir_,weight=1.,pole=None,twist=0.,roll=0.,*,relaxed=False):
    """Curl three fingers sequentially around the thumb, leaving a readable index."""
    w=np.broadcast_to(weight,(t.F,))
    fingers=pointing_pose(t,s,w,relaxed=relaxed)
    B=frame(-unit(dir_),np.array([.0,.772,.84]))@yr(deg(roll))
    hands={k:B@r for k,r in fingers.items()}
    t.solve_arm(s,reach,pole=pole,twirl=twist,palm=hands['Wrist'+side(s)],hand_map=hands,
                shoulder=yr(-s*.146*w)@zr(-s*.104*w))
    # Transport all phalanges after the arm solution to keep the wrist relaxed.
    from joints import partial
    axis=t.at('Wrist'+side(s),1)-t.at('Wrist'+side(s))
    arm=t.at('Wrist'+side(s))-t.at('Forearm'+side(s))
    r=partial(aim(axis,arm),np.maximum(0.,1.-deg(31.)/np.maximum(1.e-5,angle(axis,arm))))
    for k,m in hands.items():t.place(k,r@m)
    t.solve_log[side(s)]['peak_wrist_deg']=round(float(np.max(np.rad2deg(angle(mul(r,axis),arm)))),1)


def sheet_grip(t,s,margin,rotation,roll=0.,pole=None,twirl=0.,shoulder=None,*,receipt=False):
    """Keep a paper edge between the distal pads, with three fingers behind it.

    'margin' is a desired point on the paper edge, just under the thumb.
    'rotation' is the sheet frame in actor-local coordinates (+Z up).
    """
    h=Hand(t.who,s,'paper',t.F).perform(gesture=True)
    # Wrist space. The leading edge of the sheet is at -75 mm.
    # The cashier has wider finger pads than the lead. Match the two
    # contact surfaces to the thickness of the thermal paper.
    thumb_x=(.79,.408,-.327) if receipt else (.79,.477,-.294)
    base=np.asarray([-s*.041,-.075,.028])*h.unit
    for digit in range(5):
        path=h.paths[:,digit]
        for j,L in enumerate(length(np.diff(h.p[digit],axis=0))):
            if digit==0:
                ray=vec(-s*thumb_x[j],-(.49,1.,1.)[j],(.29,-.225,-.173)[j])
            else:
                # A light curve away from the paper at the MCP and back at DIP.
                a=(.247,.435,.507)[j]*(1.-.083*(digit-1))
                if receipt and digit==1:a+=.0448
                ray=vec(-s*np.sin(a),-np.cos(a),.057*(2.17-digit))
            path[:,j+1]=path[:,j]+unit(ray)*L
    B=rotation@zr(s*np.pi*.5)
    poses={k:B@r for k,r in h.rotations().items()}
    t.solve_arm(s,margin-mul(B,base),palm=poses['Wrist'+side(s)],hand_map=poses,pole=pole,
                twirl=twirl,shoulder=shoulder)
    return t.at('Wrist'+side(s))+mul(B,base)
