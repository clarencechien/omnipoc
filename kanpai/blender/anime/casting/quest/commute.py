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


def coast(seconds,begin,end):
    """Integrate a smooth braking profile, returning distance and travel speed."""
    active=1.-sweep(seconds,begin,end)
    travelled=np.cumsum((active+np.r_[active[0],active[:-1]])*.5)
    travelled-=travelled[0]
    return travelled/travelled[-1],active


def satchel(t,hurried):
    """The right hand carries the load. The leather case lags its grip."""
    arm=t.at('Arm.R')
    walk=t.at('Foot.R')[:,1]/.28
    speed=np.broadcast_to(hurried,(t.F,))
    v=t.t
    kick=walk*speed
    post=arm+vec(-.157-.013*np.sin(v*4.31),-.048-.112*kick,-.412+.026*kick**2)
    swing=np.sin(3.2*v)*.026-.201*kick
    rotation=zr(-.069*speed)@xr(pi*.5+swing)
    grip=pinch_grip(t,-1,post,rotation,[-.693,.723,-.371],31.,twirl=-3.*kick)
    # Rotate about the long axis of the rounded grip. The bag itself
    # hangs down under gravity and swings through on deceleration.
    axis=grip[:,:3,2]
    y=unit(np.cross([0.,0.,1.],axis))
    B=np.stack((axis,y,np.cross(axis,y)),-1)
    t.case=t.world@rigid(B@yr(.074-.036*kick),grip[:,:3,3])


def last_train(w):
    from gait import walk
    from joints import triangle,lowpass
    # Eight steps before the train. Use the recorded support phase,
    # lengthen the stride, swing the shoe clear and re-solve both knees.
    t=walk(w,'22','Lead',lambda u:(2./3.)*coast(u*4.64,2.409,2.992)[0])
    u,n=t.u,t.t
    distance,running=coast(n,2.409,2.992)
    stretch=1.133
    x=t.world[:,0,3]
    travel=(x-x[-1])*stretch
    t.locate(vec(.192+travel,-.126+.079*travel,.0),94.52)
    reach=pulse(u,.222,.43,.566,.714)
    slump=sweep(u,.558,.746)
    pant=np.sin(8.3*n)*slump
    dip=-.017*running-.023*slump+.007*pant
    t.sway(3.61*running+19.27*reach+8.72*slump,12.41*running+6.79*reach+21.63*slump+2.57*pant,
           1.27*np.sin(n*11.2)*running+2.14*slump,vec(0,0,dip))
    for s in (-1,1):
        tag='.R' if s==-1 else '.L'
        thigh,shin,foot=[k+tag for k in ('Thigh','Shin','Foot')]
        target=t.at(foot).copy()
        # The pelvis follows the breath. The shoes keep the captured
        # support height, independent of that vertical motion.
        target[:,2]-=dip
        target[:,1]*=stretch
        airborne=sweep(target[:,2],.129,.203)*running
        target[:,2]=lowpass(target[:,2]+.071*airborne,4)
        R=xr(deg(13.14*airborne))@t.R[foot]
        # The strip is raised above the stone. Use the actual width of
        # the sole and blend into the higher target at its edges.
        ankle_y=point(t.world,target)[:,1]
        face=ankle_y+.016*s
        tile=pulse(face,-.509,-.455,-.034,.012)
        z=-.0025+.0131*tile
        # Contact profile of the Lead shoe, heel to toe (mm from ankle).
        profile=np.array([[59.2,-128.92],[-31.6,-128.92],[-143.,-128.65],
                          [-150.,-128.48],[-157.,-127.98],[-218.,-121.45]])*.001
        floor=z-(R[:,2,1:]@profile.T).min(1)
        # Keep the swing while rolling onto the front of the shoe.
        target[:,2]=np.maximum(floor+.00045,target[:,2]+z)
        root=t.joint(thigh)
        knee,ankle=triangle(root,target,t.L(thigh),t.L(shin),np.array([s*.057,-1.,.0]),.99993)
        turn=aim(t.bone(thigh),knee-root)
        t.place(thigh,turn)
        t.place(shin,aim(mul(turn,t.bone(shin)),ankle-knee)@turn)
        t.place(foot,R)
    t.head(12.14*running+18.2*reach+26.*sweep(u,.68,.981),13.*running+14.113*reach-2.43*slump-5.97*pant,
           -4.1*reach+1.63*pant,.218)
    t.acting(brows=.234+.341*reach-.526*slump,smile=.117+.221*sweep(u,.784,.98),
             blink=np.maximum(blink(u,.126,.478,.817,width=.024),pulse(u,.578,.647,.717,.854)),
             press=.217*reach,jaw=.293+.165*reach+.136*np.sin(n*9.72)+.093*slump,round=.311*reach+.255*slump,
             look_x=.067+.429*reach+.161*slump,look_up=.176*running-.172*slump,
             cheek=.136,wide=.131+.284*reach-.117*slump,asym=.112*np.sin(n*3.17))
    satchel(t,running)
    sh=t.at('Arm.L')
    swing=lowpass(t.at('Foot.L')[:,1],3)/.31
    low=sh+vec(.052,-.224-.148*swing,-.246+.151*swing)
    out=sh+vec(.043,-.441,.119+.047*np.sin(n*3.2))
    down=sh+vec(.082,-.066-.018*pant,-.415+.026*pant)
    target=cross(cross(low,out,reach),down,slump)
    direction=unit(vec(.083,-.817+.395*slump,.167*running+.23*reach-.944*slump))
    t.solve_arm(1,target,pole=[.529,.58,-.631],roll=16.+23*reach,
                open_hand=True,direction=direction,twirl=-14*reach,
                shoulder=yr(-.158*reach)@zr(-.219*reach))
    t.vocal=.493
    t.route=travel
    return t


def riverwalk(w):
    from gait import walk,travel,toe_off
    t=walk(w,'23','Lead',lambda u:.582*coast(u*4.6,2.156,3.27)[0])
    u=t.u
    _,speed=coast(t.t,2.156,3.27)
    travel(t,(-2.176,-.039,-.001),90.)
    toe_off(t)
    smile=sweep(u,.688,.968)
    look=sweep(u,.446,.827)
    t.sway(22.43*look,3.39*speed-6.574*look,.975*np.cos(t.phase))
    t.head(19.563*look-45.372*smile,-10.23+18.762*look+6.24*smile+1.87*np.cos(t.phase),
           4.43*look,.174)
    t.acting(smile=.16+.529*smile,brows=-.054+.241*look,wide=.072*look,press=.074*speed,
             cheek=.132+.367*smile,blink=blink(u,.182,.543,.87,width=.024),
             jaw=.126+.064*np.sin(t.phase)+.095*smile,round=.114*speed,look_x=.26*look,
             look_up=-.133+.303*look,asym=-.17+.352*smile)
    satchel(t,.444*speed)
    t.vocal=.632
    return t
