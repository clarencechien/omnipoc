"""Office choreography. The same pen, work board and paper colour recur through the song."""
from math import pi,tau
import numpy as np
from joints import vec,xr,yr,zr,point,rigid,mul,T,unit,frame,angle,aim,partial,length
from bones import side
from handpose import Hand
from players import Performance,cross,track,sweep,pulse,blink,deg
from gestures import hang,pinch,number_one
from gait import walk,travel,steady
from celebrate import pinch_grip


def lead_in(w):
    t=walk(w,'17','Lead',[(0.,.031),(.619,.031),(.741,.082),(1.,.281)])
    u=t.u
    step=sweep(u,.579,.821)
    delta=t.world[:,0,3]-t.world[0,0,3]
    t.locate(vec(1.275-.838*delta,.021+.481*delta,0.),-9.-92.*step)
    remove=pulse(u,-.092,.113,.234,.38)
    unclip=pulse(u,.097,.187,.249,.354)
    roll=pulse(u,.271,.426,.648,.843)
    tuck=sweep(u,.432,.596)
    lean=pulse(u,.611,.734,.843,.982)
    t.sway(6.29*remove-8.361*roll-10.314*step,1.647+4.479*remove+2.561*roll+1.819*lean,1.474*np.sin(t.phase))
    t.head(11.73*remove+4.31*roll-24.77*step,-14.1-3.47*remove-1.324*roll+27.23*step,
           4.122*remove-6.97*step,.176)
    t.acting(smile=.241+.227*unclip+.284*step,brows=.116+.288*unclip+.197*tuck,
             jaw=.148+.162*roll+.135*step,press=0.,cheek=.141+.298*step,wide=.121*step,
             blink=blink(u,.127,.356,.611,.943,width=.025),look_x=.19*remove-.316*step,look_up=-.29*(1.-step)+.091*step,
             asym=.134*np.cos(t.phase),round=.126*unclip)
    t.vocal=.849
    # Left forearm comes across to meet the right hand. Maintain clearance
    # between its knuckles and the jacket closing.
    sh=t.at('Arm.L')
    parked=sh+vec(.064,-.108,-.413)
    offered=vec(.044,-.316,1.157+.015*np.sin(t.phase))
    path=cross(parked,offered,roll)
    path[:,1]-=.079*np.sin(roll*pi)
    t.solve_arm(1,path,roll=33*roll,pole=vec(.722+.331*roll,.414-.23*roll,-.693+1.09239*roll),twirl=-19.421*roll,
                direction=vec(-.2-.481*roll,-.21+.249*roll,-.88+.144*roll),bend=8.39*roll)
    lower=unit(t.at('Forearm.L')-t.at('Wrist.L'))
    watch=t.at('Wrist.L')+lower*(.035+.020*tuck)[:,None]
    ch=t.at('Chest',1)
    chest=t.R['Chest']
    # Clip on the lapel, lift it clear, then tuck the badge into the breast pocket.
    down=sweep(u,.181,.341)
    rel=sweep(u,.337,.46)
    pocket=ch+mul(chest,vec(.089-.013*unclip,-.144-.083*unclip,-.068+.063*unclip-.137*down))
    before=vec(-.164,-.304,1.069)
    over=pulse(u,-.154,.069,.624,.832)
    tip=cross(before,cross(pocket,watch+vec(.04664,-.07365,.09948),rel),over)
    tip[:,1]-=.048*np.sin(pi*rel)
    tip[:,2]+=.092*pulse(u,.331,.377,.404,.451)
    tip[:,2]+=.056*pulse(u,.563,.634,.716,.848)
    tip[:,1]-=.048*pulse(u,.527,.66,.739,.866)
    tip[:,0]-=.128*pulse(u,.568,.673,.716,.861)
    fall=sweep(u,.598,.872)
    tip=cross(tip,t.at('Arm.R')+vec(-.078,-.159,-.494),fall)
    axis=unit(vec(.732-.529*fall,-.651+.161*fall,.17-.513*down+.472*rel-.926*fall))
    axis[:,2]+=.19*pulse(u,.043,.201,.376,.437)
    axis[:,2]+=.118*pulse(u,.251,.295,.392,.447)
    axis[:,1]+=.091*pulse(u,.081,.177,.36,.438)
    axis=unit(cross(axis,np.array([.94,-.45835,-.22562]),pulse(u,.319,.438,.56,.736)))
    loose=1.-pulse(u,-.061,.077,.286,.412)-pulse(u,.369,.495,.566,.713)
    pos,B=pinch(t,-1,tip,axis,loose,-12.+7.7*rel,[-.779,.219,-.613],19.67*over,
                yr(.096*over)@zr(.211*over))
    off=vec(.038,0.,-.034)
    orientation=zr(deg(-5.42+21.53*unclip))@xr(deg(-3.646-3.914*unclip))@yr(deg(4.7*unclip))
    t.badge=t.world@rigid(orientation,pos+mul(orientation,off))
    t.roll=tuck
    t.dial=point(t.world,watch)
    return t


def partner(w,name):
    t=Performance(w,'17',name,'28d',lambda u:.021+.186*u)
    u=t.u
    s=1 if name=='Junior' else -1
    t.locate((-1.537,.721,0.) if s==1 else (-.678,.759,0.),s*56.)
    answer=sweep(u,.577,.89)
    nod=2.3*np.sin(t.phase*3.672)
    t.sway(s*4.16+3.157*np.cos(t.phase),1.7+nod+3.141*answer,-s*3.31*np.sin(6*u))
    t.head(s*13.46+24.*answer,-2.+2.*nod-3.4*s,-s*6.1+5.14*answer,.22)
    t.acting(press=0.,jaw=.214+.132*np.cos(u*35+t.index)+.167*answer,
             blink=blink(u,.143+.052*t.index,.781+.031*t.index,width=.024),smile=.49+.331*answer,
             cheek=.341+.17*answer,brows=.217+.158*np.sin(t.phase),round=.125+.059*np.cos(14*u),
             look_x=.213*s+.24*answer,look_up=-.127*s,wide=.078*answer,asym=.173*s)
    hang(t,s,high=.078 if name=="Pony" else .019)
    sh=t.at('Arm'+side(-s))
    lift=.5+.5*np.cos(t.phase*1.59)
    here=sh+vec(-s*.08,-.239-.047*lift,.013+.109*lift+.014*nod)
    t.solve_arm(-s,here,open_hand=True,direction=vec(.138*s,-.873,.316+.318*lift),
                roll=-s*42,pole=[-s*.817,.27,-.531],twirl=s*11.)
    return t


def coffee(w):
    t=Performance(w,'18','Lead','28d',lambda u:.01+.123*u)
    t.locate((-.663,1.016,0.),45.)
    u=t.u
    v=t.t
    pour=pulse(u,.026,.228,.806,.952)
    check=pulse(u,.19,.335,.472,.599)
    swirl=5.246*v+.526
    t.sway(-2.13*pour+3.27*check,3.17*pour-2.13*check,1.32*np.sin(t.phase))
    t.head(6.1-19.12*check,-13.36+7.124*check+2.1*np.cos(t.phase),3.36*check-2.1*pour,.157)
    t.acting(press=0.,smile=.36+.194*pour+.132*check,cheek=.24+.147*check,
             blink=blink(u,.124,.379,.722,width=.026),jaw=.124+.08*np.sin(6.14*v)**2,round=.09,
             look_x=.141-.436*check,look_up=-.316+.274*check,brows=.123+.239*check,
             wide=.057*check,asym=.172*np.cos(t.phase))
    t.vocal=.773
    hang(t,1,-.027,0.,.014)
    spout=np.array([.176,-.187,.08])
    center=vec(.05+.016*np.cos(swirl)*pour,-.573+.015*np.sin(swirl)*pour,1.315+.016*np.cos(t.phase))
    rot=zr(deg(-3.18+1.03*np.sin(t.phase)))@xr(deg(-4.1+8.2*pour))@yr(deg(3.21+20.48*pour))
    hold=center-mul(rot,spout)
    # Allow the palm to rotate about the cylindrical handle without
    # steering the spout.
    t.amber(-1,hold,rot@zr(deg(30.+2.*pour)),[-.721,.812,-.517])
    t.props['.R']=rigid(rot,t.props['.R'][:,:3,3])
    t.pot=t.world@t.props['.R']
    t.nozzle=point(t.pot,spout)
    return t


def hurry(w):
    t=steady(w,'18','Junior')
    # Move past camera once with the original carried files.
    local=np.linalg.inv(t.world)@t.stack
    travel(t,(-1.571,-.596,0.),90.)
    t.stack=t.world@local
    t.acting(press=.084,brows=-.328+.347*sweep(t.u,.29,.457),smile=.139+.413*sweep(t.u,.464,.683),
             jaw=.182+.176*np.sin(t.phase*2.14)**2,wide=.136+.15*np.cos(t.phase)**2,look_up=-.117)
    return t


TEAM=('Bob','Junior','Lead','Pony','Senior')


def sortie(w,who):
    """Face the red wall, peel from the outside in, pivot into the next beat."""
    j=TEAM.index(who)
    t=Performance(w,'20',who,'28d',lambda u:.028+.151*u)
    u=t.u
    s=(1,-1,1,1,-1)[j]
    t.sign=s
    bias=(.013,.047,.071,.03,0.)[j]
    ctr=j==2
    turn=sweep(u,.393+bias,.693+bias)
    spin=s*((175.1-131.9*turn) if not ctr else 175.1-180.88*turn)
    tuck=pulse(u,.227+bias,.367+bias,.531+bias,.627+bias)
    hit=.789+.052*(j>2)
    close=pulse(u,hit-.132,hit,hit+.018,hit+.13)
    release=sweep(u,hit+.027,hit+.17)
    wide=pulse(u,hit-.271,hit-.129,hit+.043,hit+.261)
    lift=sweep(u,.438+bias,.648+bias)
    bounce=np.sin(pi*turn)**2
    x=(j-2)*.72
    t.locate(vec(x+s*.012*turn,1.219-.058*turn-.216*turn*ctr,.008*close),spin)
    t.sway(s*(4.126*tuck-13.56*bounce+2.435*close),3.68+3.138*tuck-4.87*turn+4.794*close,
           1.913*np.sin(t.phase)+s*(3.62*close-2.74*bounce),vec(.018*s*turn,0.,-.031*bounce))
    t.head(s*(-25.*bounce+18.41*turn)-27.41*turn*ctr,3.16+4.1*np.sin(t.phase*2.)-7.972*tuck+
           (.82 if j in (1,4) else 6.73)*turn,3.794*s+4.1*np.cos(t.phase),.092)
    t.acting(jaw=.231+.289*turn+.114*np.sin(t.t*10+t.index),
             smile=.38+.426*turn+.169*close,press=.04-.04*turn,wide=.124*turn,
             brows=.166+.32*close+.081*np.cos(t.phase),look_x=.27*s*turn,
             look_up=.112+.163*close,blink=np.maximum(blink(u,.306+bias,.593+bias,.943+bias,width=.023),.444*close),
             cheek=.234+.337*turn+.244*close,asym=.175*s)
    t.vocal=.83*turn if ctr else .521*turn
    t.hit,t.open,t.raise_up,t.peel=close,wide,lift,tuck
    t.mid=x+.36*s
    for a in (-s,s):
        tag=side(a)
        sh=t.at('Arm'+tag)
        r=u-bias-.104*(a!=s)
        reach=pulse(r,-.031,.097,.143,.29)+pulse(r,.238,.299,.319,.441)
        shake=np.sin(r*26.+t.index*.123)
        wrist=sh+vec(.027*a-.043*shake,-.244-.144*reach,.027+.118*reach+.051*shake)
        # Keep the smaller arm within its reach cone.
        depth=.338 if who=='Pony' else .366
        wrist[:,1]=np.maximum(wrist[:,1],-depth)
        dest=point(t.world,wrist)
        if a==s:
            t.board_reach=dest
            t.initial=wrist
            if not ctr:continue
        lower=sh+vec(a*.073+.021*np.sin(t.phase),-.129-.083*close,-.366+.121*close)
        if ctr:
            goal=sh+vec(a*(.063+.036*np.sin(t.phase)),-.251+.158*close,.057+.347*close-.127*release)
            here=cross(wrist,goal,lift)
            pinch_grip(t,a,here,zr(deg(12*a))@xr(deg(6.-22*turn)),[a*.612,.223,-.731],23.,yr(-a*.209*lift))
            t.props.pop(tag,None)
        else:
            here=cross(wrist,lower,sweep(u,.437+bias,.647+bias))
            t.solve_arm(a,here,direction=vec(.02*a,-.613+.405*lift,.924-1.889*lift),roll=-a*34.*(1.-lift),
                        twirl=-13*a*turn,pole=[.751*a,.227,-.63],open_hand=True)
    return t


def palm_pass(t,clearance,remember,finish=False):
    """Solve the paired high-five in a shared plane in front of the board."""
    s=t.sign
    tag=side(s)
    u=t.u
    meet=t.hit
    R=T(t.world[:,:3,:3])
    sh=t.at('Arm'+tag)
    grab=vec(t.mid-s*clearance,1.169+.007*s,1.386-.009*s)
    near=mul(R,grab-t.world[:,:3,3])
    prep=sh+vec(s*.007,-.199,.072+.082*t.open)
    here=cross(cross(t.initial,prep,t.raise_up),near,meet)
    elbow=[s*.593,.038,-.893]
    if finish:
        # Separate the elbows before the palms meet. Change the pole in
        # world space while each torso turns, with an earlier start than
        # the wrist approach. The two partners keep a shared contact plane.
        place=sweep(np.arange(1,t.F+1),66,92)
        right_pair=t.who in ('Pony','Senior')
        plane=-.038 if right_pair else .037
        recoil=.037 if right_pair else .021
        lift=.003 if right_pair else .005
        offset={'Bob':.01197,'Junior':.01297,'Pony':.012,'Senior':.015}[t.who]
        d=(plane-s*(offset+recoil*(1.-meet)))*place
        here+=mul(R,vec(d,-.124*place,lift*place))
        elbow=cross(elbow,mul(R,vec(-.53*s,.148,-.893)),place)
        t.contact_plane=t.mid+plane*place
    v=unit(vec(-s*.117,-.581,.811))
    rest=frame(-v,[-s,.249,.471])
    slap=R@frame([0.,0.,-1.],[0.,-1.,0.])
    orient=partial(slap@rest.T,t.raise_up)@rest
    if finish:
        # Use the heel of the palm instead of striking with a cuff.
        pitch=.152 if right_pair else .143
        orient=R@yr(s*pitch*place*meet)@T(R)@orient
    h=Hand(t.who,s,'welcome',t.F).perform(gesture=True)
    for digit in range(5):
        path=h.paths[:,digit]
        for k,span in enumerate(length(np.diff(h.p[digit],axis=0))):
            if digit==0:
                ray=vec(s*(-.112,.08,.24)[k],-1.,(1.36,.714,.284)[k])
            else:ray=vec(-s*(.028+.132*(1-meet)),-1.,(.024+.066*meet)*(2.51-digit))
            path[:,k+1]=path[:,k]+unit(ray)*span
    poses={k:orient@v for k,v in h.rotations().items()}
    swiv=yr(-s*.12*t.raise_up)@zr(-s*.171*t.raise_up)
    t.solve_arm(s,here,pole=elbow,shoulder=swiv@remember,
                palm=poses['Wrist'+tag],hand_map=poses,twirl=-s*13.*t.raise_up)
    wri=t.at('Wrist'+tag)
    fore=unit(wri-t.at('Forearm'+tag))
    finger=unit(t.at('Wrist'+tag,1)-wri)
    fix=partial(aim(finger,fore),np.maximum(0.,1.-deg(33.2)/np.maximum(angle(finger,fore),1.e-6)))
    for k,v in poses.items():t.place(k,fix@v)
    t.solve_log[tag]['peak_wrist_deg']=round(float(np.rad2deg(angle(fore,t.at('Wrist'+tag,1)-wri)).max()),1)
    # The inside envelope of the thumb, fingers and metacarpals at the slap.
    from handpose import sizes
    x=t.world_at('Wrist'+tag)[:,0]
    pads=[s*x+.021*sizes(t.who)]
    for d in range(1,6):
        for k in range(1,4):
            tip=t.world_at(f'Finger.{d}.{k}'+tag,1)[:,0]
            pads.append(tip*s+(.0119-.0015*k)*sizes(t.who))
        base=t.world_at(f'Finger.{d}.1'+tag)[:,0]
        if d!=1:pads.append(s*(x*.5+base*.5)+.0218*sizes(t.who))
    return np.max(pads,axis=0)


def team(w):
    people=[sortie(w,n) for n in TEAM]
    for j in [0,3]:
        pair=people[j:j+2]
        bases=[t.R['Clavicle'+side(t.sign)] for t in pair]
        gap=[np.full(pair[0].F,.027) for _ in pair]
        for step in range(5):
            for k,t in enumerate(pair):
                # Keep the clavicle in its bind-relative starting pose on
                # each iteration. The forearm and fingers are solved anew.
                bone='Clavicle'+side(t.sign)
                t.place(bone,bases[k])
                limit=palm_pass(t,gap[k],np.eye(3),finish=step==4)
                if step==4:
                    # This is only the skeletal probe. inspect_fives.py uses
                    # the evaluated hands, sleeves and both cuff surfaces.
                    t.hit_error=limit-t.sign*t.contact_plane
                else:
                    miss=limit-t.sign*t.mid
                    gap[k]+=np.clip(miss-.0023,-.015,.019)*sweep(t.hit,.71,.998)
    return people
