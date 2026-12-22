"""Seated and standing beats at the long table, in the actor's anatomical frame."""
from math import tau,pi
import numpy as np
from joints import (vec,frame,rigid,point,mul,unit,T,length,yr,zr,xr,aim,
                    around,angle,partial,lowpass)
from bones import side
from handpose import Hand, sizes
from players import Performance, sweep, pulse, blink, deg, track, cross, ortho
from gestures import hang, pinch

def pinch_grip(t,s,wrist,orientation,pole=None,limit=29.,shoulder=None,twirl=0):
    """Place a closed fist, retaining the clasp after limiting wrist extension."""
    tag=side(s)
    h=Hand(t.who,s,t.origin,t.F).perform(holding=True)
    name='Wrist'+tag
    poses=h.rotations()
    intended=orientation@poses[name]
    t.solve_arm(s,wrist,pole=pole,palm=intended,hand_map=poses,shoulder=shoulder,twirl=twirl)
    u=unit(t.at(name)-t.at('Forearm'+tag))
    axis=mul(intended,t.bone(name))
    correction=partial(aim(axis,u),np.clip(1-deg(limit)/np.maximum(angle(axis,u),1.e-6),0.,1.))
    rot=correction@orientation
    for k,v in poses.items():t.place(k,rot@v)
    t.solve_log[tag]['peak_wrist_deg']=round(float(np.rad2deg(angle(u,t.at(name,1)-t.at(name))).max()),1)
    t.props[tag]=rigid(rot,t.at(name)-mul(rot,h.off))
    return t.props[tag]


def captain(w):
    t=Performance(w,'09','Lead','28d',lambda u:.018+.163*u)
    u=t.u
    # Half beat to gather the joke. Two orders to the left, then one forward.
    t.locate((-.043,.853,0),-9.)
    left=pulse(u,.019,.232,.443,.687)
    up=track([(0.,0.),(.063,.018),(.233,1.),(.335,.806),(.41,.938),(.591,.653),
              (.769,.845),(.885,.684),(1.,.398)],u)
    push=pulse(u,.48,.689,.741,.914)
    laugh=sweep(u,.621,.811)
    wave=2.14*np.sin(31*u)
    t.sway(5-18*left+8.6*push,4.2-7.31*up+4.68*push+1.26*np.sin(14*u),
           4.3-6.4*left-1.87*np.sin(t.phase))
    t.head(-9.-17.6*left+23.85*push+13.*laugh,-14+17.52*left+8.21*push+wave+15.*laugh,
           7.3*left-4.2*push-5.126*laugh,.137)
    t.acting(press=0.,smile=.494+.206*up+.288*laugh,cheek=.267+.417*laugh,brows=.34*up+.129*np.sin(14*u),
             jaw=.221+(.293+.21*np.sin(37*u))*up+.102*laugh,round=.413*push,wide=.2*left,
             look_up=-.28+.31*left+.124*push,look_x=.14-.56*left+.162*push,
             blink=np.maximum(blink(u,.14,.48,.861,width=.024),.56*laugh),
             asym=.33*np.sin(8*u))
    sh=t.at('Arm.R')
    wrist=sh+vec(-.094-.177*left+.039*push,-.324-.083*push-.037*left,
                 -.268+.462*up+.027*np.sin(28*u))
    m=pinch_grip(t,-1,wrist,zr(deg(-9-17*left+12*push))@yr(deg(-17-20*left+12*push))@
                 xr(deg(9.-16*up+13*push)),[-.786,.25,-.704],28.,yr(.161*up)@zr(.18*up),12.*up)
    # A round handle lets the paper face stay broadside to the audience.
    shaft=m[:,:3,2]
    x=unit(np.cross([0,1.,0],shaft))
    disk=np.stack((x,np.cross(shaft,x),shaft),-1)
    t.fan=t.world@rigid(disk@zr(deg(-15.*left+11*push)),m[:,:3,3])
    hang(t,1,-.04,-9.,.022*np.sin(t.phase))
    t.vocal=.847
    return t


def palm_gap(t):
    """Shaped collision probes for knuckles, fingertip pads and thenar eminences."""
    probes={}
    for sign in (-1,1):
        hand=side(sign)
        c=[];rad=[]
        for d in range(1,6):
            for j in range(1,4):
                key=f'Finger.{d}.{j}'+hand
                u,v=t.at(key),t.at(key,1)
                c.extend((u,(u+v)*.5))
                r=[.0137,.0113,.0116,.0103,.0093][d-1]*[1,.856,.745][j-1]
                rad.extend((r,r*.913))
                if j==3:c.append(v);rad.append(.0064)
        for d in range(2,6):
            u=t.at('Wrist'+hand)
            v=t.at(f'Finger.{d}.1'+hand)
            c.extend([u*.6+v*.4,u*.28+v*.72])
            rad.extend([.022,.019])
        probes[sign]=np.stack(c,1)
    rad=np.array(rad)*sizes(t.who)
    d=probes[1][:,:,None]-probes[-1][:,None,:]
    # Minimise lateral clearance, even if a digit started on the wrong
    # side. A pure nearest-distance solve can keep thumbs interlocked.
    span=rad[None,None,:]+rad[None,:,None]
    left=span**2-d[...,1]**2-d[...,2]**2
    gap=np.where(left>=0.,d[...,0]-np.sqrt(np.maximum(left,0.)),1.)
    return gap.min(axis=(1,2))


def applaud(t,weight,rate=2.36,phase=0.,hold=False):
    """Time the approach, palm impact and release independently of body sway."""
    u=t.u
    a=tau*rate*t.t+phase
    open_=np.zeros_like(u) if hold else (.5-.5*np.cos(a))**.869
    lift=np.broadcast_to(weight,(t.F,))
    focus=t.at('Chest',1)+vec(.019*np.sin(t.phase),-.266+.012*np.sin(a),.014+.012*np.cos(a*.5))
    if hold:
        focus=t.at('Skull',1)+np.array([0.,-.235,-.204])
    calls=[]
    near=.034+.103*open_
    for s in (-1,1):
        p=focus+vec(0.,.015*s,-.073+.012*s+.019*open_)
        rest=t.at('Arm'+side(s))+vec(s*.077,-.241,-.143) if t.seated else t.at('Arm'+side(s))+[s*.062,-.161,-.312]
        here=cross(rest,p,lift)
        here[:,1]-=.079*np.sin(pi*lift)
        out=unit(vec(-s*(.028+.28*open_),-.604-.063*s-.152*(t.who=="Bob")+.186*open_*(t.who=="Senior"),.818))
        low=[-.16*s,-1.,-.22] if t.seated else [-.243*s,-.968,-.441]
        aimdir=unit(cross(np.broadcast_to(low,here.shape),out,lift))
        h=Hand(t.who,s,'welcome',t.F).perform(gesture=True)
        B=frame(-aimdir,vec(.024*s,.571+.098*open_,.921))
        # Keep thumb pads to the outside, and articulate relaxed, nearly
        # straight fingers during contact. Preserve each measured length.
        for digit in range(5):
            path=h.paths[:,digit]
            for j,span in enumerate(length(np.diff(h.p[digit],axis=0))):
                if digit==0:axis=vec(s*(.126-.18*open_),-.91,(.76,.426,.117)[j])
                else:
                    flex=(.009,.057,.096)[j]+.008*digit+.101*open_
                    axis=vec(-s*flex,-1.,(2.37-digit)*(.033+.035*open_))
                path[:,j+1]=path[:,j]+unit(axis)*span
        poses={k:B@v for k,v in h.rotations().items()}
        clav='Clavicle'+side(s)
        t.place(clav,zr(-s*.207*lift)@yr(-s*.07*lift)@t.R[clav])
        calls.append((s,here,poses))
    for step in range(4):
        for s,here,poses in calls:
            t.solve_arm(s,here+vec(s*near*lift,0.,0.),palm=poses["Wrist"+side(s)],hand_map=poses,pole=[s*.182,.107,-.957],
                        twirl=-20*s*lift)
        gap=palm_gap(t)
        if step==3:break
        # Pull both hands apart along the lateral axis and solve the two
        # elbows again. Preserve small offsets between the different claps.
        strength=lift*sweep(open_,.295,.046)
        near+=np.clip((.00094+.156*open_-gap)*strength*.5,-.009,.013)
    t.clap_gap=gap


def neighbours(w,shot,who):
    from dining import park,react,wave
    t=Performance(w,shot,who,'11',lambda u:.015+.153*u)
    u=t.u
    k=t.index
    s=1 if who in ('Junior','Bob','Host') else -1
    left=k%2
    n=t.t
    dt=.069 if left else .123
    up=shot=='09'
    switch=shot=='26'
    wait=track([(0,.22),(.181,.31),(.56,.71),(.689,.48),(.783,.15),(1.,.025)],u) if switch else 0.
    cue=sweep(u,.717+dt*.4,.837+dt*.41) if switch else sweep(u,dt,dt+.147)
    if shot=='27':cue=np.ones_like(u)
    nod=np.sin(7.9*n+k*1.1)
    laugh=(1.-wait)*(.5+.5*cue)
    bob=np.sin(15.91*n+.371*k)*laugh
    if who in ('Bob','Pony'):
        t.locate((-s*.594,-.736,0),s*143)
        s=-s
    if who=='Host':
        t.head(16+4*nod,-5.-7.*wait+3.36*nod,1.8*nod,.33)
        wave(t,1,.23,.42,.731,.986,2.05)
        park(t,-1)
    else:
        t.sway(s*(6.22+3.31*np.cos(n*1.971+1.71*k)),1.24-5.81*laugh+3.51*wait+2.063*bob,
               -s*(1.8+2.24*nod)+.65*bob)
        t.head(s*(19.6+3.37*nod+5.6*cue),-4.+(18.3 if up else 3.176)+4.2*laugh-9.41*wait+3.11*nod,
               -s*5.3+3.11*bob,.31)
        if shot in ('10','26','27'):
            applause=cue if shot!='10' else sweep(u,dt*.49,dt+.137)
            applaud(t,applause,2.136+.069*k,.674*k)
        elif shot=='09' and who=='Junior':
            applaud(t,sweep(u,.242,.49),2.61,.63)
        else:
            for side_ in (-1,1):park(t,side_)
    t.acting(press=0.,smile=.379+.576*laugh,cheek=.169+.514*laugh,brows=.139+.188*cue+.114*nod,
             jaw=.082+.483*laugh+.138*bob,look_up=-.18-.12*wait+(.531 if up else .161)*cue,
             look_x=s*(.21+.146*np.cos(2.53*n+k)),wide=.061+.058*nod,round=.109*wait,
             blink=np.maximum(blink(u,.019+.036*k,.404+.048*k,.809+.029*k,width=2.86/t.F),
                              np.clip((laugh-.59)*(.99+.71*nod),0.,1.)),asym=.132*nod)
    return t

def delivery(w):
    """Place the platter in the diners' eyeline. The server remains behind the near plane."""
    t=Performance(w,'10','Host','28d',lambda u:.031+.17*u)
    u=t.u
    carry=sweep(u,-.082,.209)
    land=sweep(u,.101,.209)
    free=sweep(u,.207,.273)
    back=sweep(u,.224,.371)
    center=vec(-.053*(1.-carry),.324-.554*(1.-carry),.72557+.142*(1.-land))
    t.locate(center+vec(.0,-.574-.446*back,-1.079+.087*back),180.)
    t.platter=center
    for sign in (-1,1):
        h=Hand('Host',sign,'offer',t.F).perform(gesture=True)
        wrist=vec(sign*(.164+.095*free),-.392+.018*back,1.118-.004*free)
        # The thumb curls over the outer lip. Four fingers support the
        # footed plate from below. Clear the rim before pulling back.
        for d in range(5):
            path=h.paths[:,d]
            for j,L in enumerate(length(np.diff(h.p[d],axis=0))):
                if d==0:
                    axis=vec(-sign*((.759,.318,-.328)[j]+.089*free),-1.,(.667,-.147,-.783)[j])
                else:
                    axis=vec(-sign*((-.017,.079,.14)[j]+.027*back),-1.,(2.46-d)*.022)
                path[:,j+1]=path[:,j]+unit(axis)*L
        tilt=zr(-sign*(.064+.138*back))@yr(sign*(pi*.5-.112*free))
        r={k:tilt@v for k,v in h.rotations().items()}
        t.solve_arm(sign,wrist,palm=r['Wrist'+side(sign)],pole=[sign*.459,.712,-.186],
                    hand_map=r,twirl=-9*sign)
    return t


def birthday(w,shot):
    from dining import park,wave
    t=Performance(w,shot,'Lead','11',lambda u:.011+.16*u)
    u=t.u
    n=t.t
    if shot=='10':
        # Read the number of candles, do a double take, then wave away the count.
        shock=pulse(u,.031,.131,.152,.304)
        read=pulse(u,.134,.252,.321,.462)
        no=pulse(u,.268,.412,.627,.782)
        laugh=sweep(u,.325,.503)
        thanks=sweep(u,.712,.923)
        head=track([(0.,-4.),(.122,-1.),(.237,9.),(.386,-18.),(.526,11.),(.637,-5.),
                    (.738,24.),(.834,19.),(.964,-9.),(1.,-6.)],u)
        t.sway(-2+head*.241,-6.6*shock+11.21*read-5.4*no+6.08*thanks+1.24*np.sin(n*9.6),
               -4.36*no+4.1*thanks+1.27*np.cos(t.phase))
        t.head(head,-5+8.1*shock-12.17*read+9.52*no-4.11*thanks+1.7*np.sin(n*6.27),
               5.2*no+1.78*np.cos(t.phase),.16)
        t.acting(press=0.,smile=.396-.217*shock+.527*laugh,cheek=.246+.476*laugh,
                 wide=.361*shock,brows=.134+.57*shock+.178*no+.085*np.sin(n*6.33),
                 blink=np.maximum(blink(u,.039,.218,.42,.59,.837,width=.016),
                                  .73*pulse(u,.353,.437,.556,.65)),
                 jaw=.137+.32*shock+.37*laugh+.163*np.sin(n*14.)*laugh,
                 round=.67*shock,look_up=-.296+.212*laugh-.187*read,
                 look_x=.21*np.sin(n*7.)*read+head*.012,asym=.15+.21*np.cos(n*2.1))
        wave(t,-1,.276,.423,.637,.784,6.93)
        park(t,1)
        t.vocal=.811
    elif shot=='26':
        wish=pulse(u,.031,.187,.385,.503)
        breathe=pulse(u,.43,.521,.544,.617)
        blow=pulse(u,.531,.625,.725,.816)
        done=sweep(u,.752,.941)
        t.sway(.86*np.cos(n*2.7)-2.09*wish,9.7*wish-8.18*breathe+18.62*blow-3.78*done,
               1.395*np.sin(n*2.41)+1.892*done)
        t.head(1.82*np.cos(n*2.7)+16*done,-9.-10.4*wish+11.36*breathe-3.62*blow+14.2*done,
               -.93-2.*np.cos(n*1.936)+3.24*done,.083)
        t.acting(smile=.482+.101*wish-.451*blow+.411*done,cheek=.264+.28*done+.225*blow,
                 wide=.117*breathe,brows=.047+.352*breathe-.271*blow+.26*done,
                 blink=np.maximum.reduce([blink(u,.064,.542,.891,width=.018),
                                pulse(u,.103,.138,.376,.424),.698*blow]),
                 jaw=.138-.136*wish+.408*breathe+.023*blow+.428*done,
                 press=.46*wish,round=.27*breathe+.846*blow,look_up=-.316+.24*done,
                 look_x=.092*np.sin(n*2.136)+.067*done,asym=.13*done)
        lift=pulse(u,.012,.188,.374,.538)
        applaud(t,lift,0.,0.,hold=True)
        t.vocal=.831*(1.-pulse(u,.032,.11,.758,.852))
    elif shot=='27':
        # A beat of disbelief, a grateful bow to each side, then join the applause.
        laugh=.5+.5*np.sin(12.61*n)
        bow=pulse(u,.192,.284,.309,.382)+pulse(u,.518,.599,.619,.703)
        turn=track([(0.,15.),(.143,-18.),(.296,-23.),(.449,18.),(.588,24.),(.734,0.),(.907,-14.),(1.,1.)],u)
        ready=sweep(u,.835,.982)
        t.sway(.427*turn,-4.9+3.91*laugh+14.23*bow+6.14*ready,2.314*np.cos(3.357*n))
        t.head(turn,8.374-14.7*bow-14.3*ready+1.9*np.sin(t.phase),-5.73*np.cos(1.346*n),.143)
        t.acting(press=0.,smile=.927-.166*bow,cheek=.669-.096*bow,brows=.214+.261*bow+.096*np.cos(t.phase),
                 jaw=.427+.237*laugh-.204*bow,wide=.069*ready,round=.106*bow,
                 blink=np.maximum.reduce([blink(u,.12,.455,.664,.94,width=.012),
                              .79*bow,.47*(1.-ready)*laugh]),
                 look_up=-.103-.119*bow-.172*ready,look_x=.014*turn,asym=.159*np.cos(n*3.66))
        applaud(t,pulse(u,.327,.414,.827,.961),2.284,1.2)
        t.vocal=.863
    return t


def encore(w,shot):
    from gestures import number_one
    t=Performance(w,shot,'Lead','11',lambda u:.019+.117*u)
    u=t.u
    second=shot=='28b'
    n=t.t
    time=pulse(u,-.067 if second else -.013,.196 if second else .179,.588 if second else .337,.861 if second else .593)
    smile=sweep(u,.268 if second else .31,.479)
    shrug=pulse(u,.476,.561,.589,.687)
    up=pulse(u,.56,.723,.914,1.126) if not second else pulse(u,.324,.527,.592,.873)
    dip=np.sin(17*u)
    t.sway(-10.6*time+4.93*up,8.974*time-5.013*smile+1.34*dip,
           -3.61*time+5.97*up+1.87*np.cos(t.phase),vec(0.,0.,.0131*shrug))
    t.head(17.08*time-24.5*up+7.339*smile,-16.41*time+10.11*smile+1.914*dip,
           4.16*time-11.271*up+4.1*smile,.181)
    t.acting(smile=.282+.667*smile,cheek=.134+.547*smile,brows=.207+.264*shrug+.14*np.cos(12*u),
             jaw=.124+.421*smile+.156*dip*up,round=.221*shrug,press=0.,wide=.165*time,
             blink=np.maximum(blink(u,.031,.45,.853,width=.027),.749*pulse(u,.583,.69,.807,.927)),
             look_x=.217*time-.176*up+.095*np.sin(n*5.633),look_up=-.123-.374*time+.22*smile,asym=.223*dip)
    target=vec(.194-.16*time,-.284-.053*time-.017*np.sin(9.*u),.842+.187*time+.024*shrug)
    direction=unit(vec(-.237-.724*time,-1.+.763*time,-.094+.147*time))
    h=Hand(t.who,1,'check',t.F).perform()
    palm=frame(-direction,vec(.0,-.514,1.))@yr(deg(-62.+8*time))@h.B
    t.solve_arm(1,target,palm=palm,twirl=-16.*time,pole=[.871,.41,-.73],
                shoulder=zr(-.216*time)@yr(-.17*shrug))
    # Strap frame from the wrist and the two ends of the forearm.
    wrist=t.at('Wrist.L')
    x=unit(t.at('Forearm.L')-wrist)
    z=unit(vec(0.,-.713+.92*time,.859))
    y=unit(np.cross(z,x))
    rot=np.stack((x,y,np.cross(x,y)),-1)
    t.watch=t.world@rigid(rot,wrist-.0132*x+.0049*rot[:,:,2])
    if second:
        high=vec(-.133,-.37,1.001+.018*dip)
        out=unit(vec(.84,-.12,.531+.14*dip))
    else:
        high=t.at('Arm.R')+vec(-.138+.04*np.sin(21*u),-.147,.225+.034*np.sin(17*u))
        out=unit(vec(.181+.121*np.sin(17*u),-.204,.951))
    low=vec(-.192,-.294,.847+.027*shrug)
    dest=cross(low,high,up)
    dest[:,1]-=.093*np.sin(pi*up)
    direction=unit(cross(np.broadcast_to([.2,-.97,-.183],out.shape),out,up))
    number_one(t,-1,dest,direction,up,[-.651,.177,-.78],17.*up,13.+31*up)
    t.vocal=.879
    return t


def sip(w,shot):
    from dining import park
    t=Performance(w,shot,'Lead','11',lambda u:.035+.131*u)
    u=t.u
    n=t.t
    quiet=shot=='28c'
    if quiet:
        lift=1.-sweep(u,-.226,.357)
        turn=sweep(u,.13,.696)
        swallow=pulse(u,-.112,-.016,.098,.212)
        drink=u*0.
        tilt=drink
    else:
        lift=pulse(u,.038,.26,.405,.623)
        turn=sweep(u,.563,.891)
        swallow=pulse(u,.384,.442,.478,.516)
        drink=pulse(u,.215,.276,.391,.457)
        tilt=pulse(u,.213,.341,.363,.447)
    sigh=pulse(u,.471,.586,.642,.788)
    t.sway(33.62*turn-4.23*drink,1.74+4.1*lift-4.11*tilt-5.28*sigh,
           -1.623*np.sin(2.3*n)-2.54*turn)
    t.head(-6.4*lift+52.58*turn+4.737*sigh,-5.+14.63*tilt+11.316*turn+5.32*swallow+1.326*np.sin(3.146*n),
           -3.11*drink+4.31*turn,.137)
    t.acting(smile=.346-.326*drink+.19*sigh+.347*turn,cheek=.244+.171*turn+.24*swallow,
             blink=np.maximum.reduce([blink(u,.054,.507,.754,width=2.86/t.F),
                             pulse(u,.186,.251,.391,.466) if not quiet else .32*swallow]),
             brows=.16+.17*turn-.152*drink+.061*np.sin(3.23*n),wide=.094*turn,
             jaw=.133+.177*sigh-.064*drink+.091*turn,press=.56*swallow,round=.121+.563*drink,
             look_up=-.17-.159*lift+.34*turn+.069*np.sin(2.34*n),asym=.116*np.cos(t.phase),
             look_x=-.179*lift+.309*sweep(u,.527 if not quiet else .085,.752 if not quiet else .347))
    park(t,1)
    # Lip edge measured from ring 16 of the pursed vowel. Align the nearest
    # point on the inner bevel, rather than aiming the wrist at the mouth.
    lip=t.at('Skull',1)+mul(t.R['Skull'],[0.,-.1379,-.0812])
    az=deg(-7.37*lift+1.41*np.sin(2.11*n))
    r=zr(az)@xr(deg(-4.36*lift-15.81*tilt-1.171*np.sin(3.01*n)*lift))
    contact=lip-mul(r,[0.,.0539,.0889])
    settle=vec(-.076+.055*sigh,-.427-.011*np.sin(n*2.14),.817+.019*lift)
    center=cross(settle,contact,lift)
    center[:,1]-=.058*np.sin(pi*lift)
    center[:,0]-=.027*np.sin(pi*lift)
    # Turn the handle slightly toward the actor as he reaches.
    post=r@zr(deg(9.38+38.2*lift))
    pos=center-mul(post,[.1202,0.,0.])
    t.amber(-1,pos,post,[-.719,.228,-.663])
    t.beer=point(t.world@t.props['.R'],[.1202,0.,0.])
    t.swallow=sweep(u,.32,.465) if not quiet else np.ones_like(u)
    t.lip_error=length(t.beer+mul(t.world[:,:3,:3]@r,[0.,.0539,.0889])-point(t.world,lip))
    t.vocal=.633 if quiet else .858*(1.-pulse(u,.139,.197,.485,.562))
    return t
