"""Woodline local, morning and last departure. Distances in metres."""
import numpy as np
from math import pi,tau
from joints import point,mul,frame,T,rigid,xr,yr,zr,angle,partial,aim,unit,length,vec
from players import Performance,cross,pulse,sweep,track,deg,blink
from gestures import hang
from handpose import Hand
from celebrate import pinch_grip


def correct(t,tip,raise_):
    """Slide the index under the rim. Solve backwards from the distal pad."""
    s=-1
    u=t.u
    h=Hand('Lead',s,'tip',t.F).perform(gesture=True)
    for d in range(5):
        v=h.paths[:,d]
        for k,L in enumerate(length(np.diff(h.p[d],axis=0))):
            if d==0:
                dest=unit(vec(.381,-.864,.68-.369*k))
            elif d==1:
                dest=unit(vec(.016+.061*k,-.989,.017))
            else:
                f=(.47,1.177,1.652)[k]+(d-2)*.164+.035*np.cos(t.phase)-.32*(1.-raise_)
                dest=unit(vec(np.sin(f),-np.cos(f),-.039*d))
            v[:,k+1]=v[:,k]+dest*L
    axis=unit(vec(.24+.06*np.sin(t.phase),.138*raise_-.874*(1.-raise_),-.283+1.143*raise_))
    B=frame(-axis,vec(.836,.157,.285))@yr(deg(-21.+12.6*raise_))
    poses={k:B@r for k,r in h.rotations().items()}
    high=tip-mul(B,h.paths[:,1,3])
    low=t.at('Arm.R')+vec(-.059,-.237,-.317+.026*np.sin(t.phase))
    wrist=cross(low,high,raise_)
    wrist[:,1]-=.118*np.sin(pi*raise_)
    t.solve_arm(s,wrist,pole=[-.504,.153,-.886],palm=poses['Wrist.R'],hand_map=poses,
                shoulder=yr(.134*raise_)@zr(.22*raise_),twirl=16.4*raise_)
    fore=t.at('Wrist.R')-t.at('Forearm.R')
    ray=t.at('Wrist.R',1)-t.at('Wrist.R')
    tilt=partial(aim(ray,fore),np.maximum(0.,1.-deg(34.)/np.maximum(1.e-6,angle(ray,fore))))
    for k,r in poses.items():t.place(k,tilt@r)
    t.solve_log['.R']['peak_wrist_deg']=round(float(np.max(np.rad2deg(angle(mul(tilt,ray),fore)))),1)
    return t.at('Finger.2.3.R',1)


def morning(w):
    t=Performance(w,'16','Lead','28d',lambda u:.022+.158*u)
    t.locate((-.142,-.018,0.),3.8)
    u=t.u
    v=t.t
    jolt=np.sin(4.275*v+.913)+.117*np.cos(v*15.73)
    up=pulse(u,.032,.235,.401,.673)
    lift=sweep(u,.253,.353)
    look=sweep(u,.439,.857)
    t.sway(9.156*look+1.978*jolt,-.681+2.961*up-4.131*look,1.785*jolt+.644*np.cos(v*8.421))
    t.head(-9.63*up+32.419*look,-12.318+5.22*lift+13.21*look+.847*np.cos(6.84*v),
           -2.16*jolt+4.42*look,.171)
    t.acting(smile=.032+.497*look,cheek=.113+.317*look,
             blink=np.maximum(blink(u,.211,.434,.748,width=.029),.736*pulse(u,.247,.288,.319,.396)),
             brows=-.242+.218*up+.551*look+.064*np.sin(t.phase),wide=.147*look,asym=.141*jolt,
             look_x=-.023-.082*up+.386*look,look_up=-.22+.382*look+.114*lift,
             jaw=.121+.107*np.sin(v*5.7)**2+.076*look,round=.073+.167*up,press=.114*up)
    t.vocal=.765
    t.rise=-.0084+.009*lift
    tip=t.at('Skull',1)+mul(t.R['Skull'],vec(-.052,-.1381,-.0339+t.rise))
    at=correct(t,tip,up)
    t.contact=length(at-tip)
    t.straphang=up
    # Each hanging grip is solved around its long axis. The strap itself
    # reaches a fixed point on the rail as the passenger rocks with the car.
    tar=vec(.333-.012*jolt,-.185+.007*np.sin(1.63*v),1.691+.0041*jolt)
    r=zr(deg(3.16*jolt))@xr(deg(-87.+2.961*np.sin(3.725*v)))@yr(pi/2)
    m=pinch_grip(t,1,tar,r,[.84,.12,-.454],32.,yr(-.267)@zr(-.121),-27.)
    t.triangle=t.world@m
    return t
