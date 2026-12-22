"""The first white hair. Pinch the strand in a mirror, then study it at arm's length."""
import numpy as np
from math import pi
from joints import xr,yr,zr,vec,mul,T,rigid,point,unit,angle,length
from players import Performance,sweep,pulse,blink,track,cross,deg
from gestures import pinch,hang


def silver(w):
    t=Performance(w,'24','Lead','28d',lambda u:.047+.173*u)
    u=t.u
    t.locate((-.143,.35,0.),-1.7)
    check=pulse(u,-.073,.116,.319,.543)
    near=pulse(u,.077,.294,.388,.576)
    tug=sweep(u,.372,.414)
    pull=sweep(u,.402,.612)
    finger=sweep(u,.526,.752)
    eye=sweep(u,.461,.633)
    smile=sweep(u,.681,.909)
    startle=pulse(u,.366,.394,.414,.491)
    t.sway(1.7*check+2.107*eye,6.21*check+1.12*np.sin(t.phase)-4.1*startle-2.191*eye,
           -3.413*check+1.2*np.sin(t.phase*.87))
    t.head(-12.634*check+14.314*eye,-5.19*check+6.423*startle+2.2*np.sin(t.phase)+7.331*smile,
           -7.413*check+7.161*eye-4.113*smile,.093)
    t.acting(smile=.173-.111*check+.612*smile,press=.24*check+.622*startle,
             cheek=.081+.39*smile,jaw=.083+.091*check+.27*eye-.14*smile+.107*np.sin(t.phase*2.3)**2,
             brows=.048+.347*check-.409*startle+.367*eye-.283*smile,asym=.175+.284*check-.146*smile,
             round=.074+.411*eye-.418*smile,look_x=.193*check+.297*eye,look_up=.228*check+.333*near+.021*eye+.113*smile,
             blink=np.maximum(blink(u,.029,.409,.758,width=.026),.321*smile),wide=.061*check+.431*eye-.359*smile)
    t.vocal=.54*smile
    hang(t,-1,0.,9.,-.009)
    head=t.at('Skull',1)
    hair=head+mul(t.R['Skull'],[.124,-.111,.141])
    a=t.at('Arm.L')
    raised=pulse(u,.07,.288,.939,1.249)
    over=hair+vec(.02*(1.-near),-.02*(1.-near),.034*(1.-near))
    end=vec(.311-.028*smile+.017*np.sin(t.phase),-.269-.063*finger,1.762-.171*finger+.026*smile+.009*np.cos(t.phase))
    here=cross(a+vec(.086,-.175,-.026),cross(over,end,pull),raised)
    here+=vec(.053*np.sin(pi*raised),-.072*np.sin(pi*raised)-.051*np.sin(pi*pull),.019*tug)
    focus=pulse(u,.132,.291,.412,.583)
    direction=unit(vec(-.161-.402*focus+.084*pull,-.632-.384*(1.-raised)+.491*focus+.291*pull,.362+.609*raised))
    heard=sweep(u,.403,.425)
    grip=1.-sweep(u,.212,.336)
    pos,r=pinch(t,1,here,direction,grip,21.-6*finger,[.782,.329,-.62],-12.*raised,
                yr(-.211*raised)@zr(-.144*raised),[.192,.978,0.],strand=True)
    # The two pads have different radii. Offset from the joint midpoint to
    # the closest pair of surface points, measured in the moving hand frame.
    t.grip_axes=t.world[:,:3,:3]@r
    tips=(t.at('Finger.1.3.L',1)+t.at('Finger.2.3.L',1))*.5
    tips+=mul(r,[.003966,.000899,.001385])
    t.tip=point(t.world,tips)
    t.base=point(t.world,hair+mul(t.R['Skull'],[-.023,.026,-.016]))
    t.catch=sweep(u,.246,.309)
    t.out=heard
    t.read=eye
    return t
