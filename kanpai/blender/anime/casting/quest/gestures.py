"""Object-space gestures with phalange lengths from the six hands in Casting."""
import numpy as np
from joints import T,rigid,mul,point,length,vec,unit,xr,yr,zr,aim,triangle,frame,around,lowpass,angle
from bones import side
from handpose import Hand
from players import Performance, cross, sweep, track, pulse, deg, blink, ortho, retime


def pinch(t,s,tip,direction,opened=0.,roll=0.,pole=None,twirl=0.,shoulder=None,up=(0.,0.,1.)):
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
    t.acting(brows=.111+.393*pulse(u,.031,.132,.386,.591)+.193*sweep(u,.78,.97),
             jaw=.126+.23*(.579+.421*np.sin(27*u))*smile+.196*nod,
             blink=blink(u,.152,.54,.884,width=.027),smile=.371+.418*smile,
             cheek=.219+.34*smile,look_x=.237+.08*np.sin(7*u),look_up=-.19+.39*sweep(u,.032,.124)+.042*np.sin(u*14),
             wide=.156*sweep(u,.696,.741),round=.176*nod,asym=.061+.134*np.sin(11*u))
    upper=t.at('Arm.R')
    target=upper+vec(.102+.068*lift,-.335-.171*lift,-.137+.297*lift+.013*np.sin(u*16))
    dest=vec(.137+.276*lift,-.937,.112+.357*lift)
    opened=.937*sweep(u,.504,.653)-.831*sweep(u,.768,.978)
    center,B=pinch(t,-1,target,dest,opened,-12+13*lift,[-.815,.308,-.716],16.23*lift,
                   yr(.163*lift)@zr(.192*lift))
    t.card=t.world@rigid(B@zr(-np.pi/2),center)
    return t
