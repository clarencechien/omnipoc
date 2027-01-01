"""New performances and camera directions on Casting's timber dining set."""
from pathlib import Path
from types import SimpleNamespace
from stage import *
from players import Performance, Troupe, sweep, pulse, blink, deg, track, cross
from location import load
from art import dress
from joints import point,mul,T,rigid,aim,frame,partial
from bones import side
from handpose import Hand
from glassware import Stein

RECIPES={'03':['Bob','Pony','Junior','Senior','Host']}
WELCOME_MUGS=((0,.32,.1),(-.645,.359,.54),(.713,.269,-.4),(-.484,-.263,.176),(.558,-.344,2.36))


def head_pos(t):
    return t.world_at('Skull',1)


def pour(p,angle=0,who='Lead',tag='.R'):
    root=blank('Reserved beer')
    mug=Stein(SimpleNamespace(who=who),SimpleNamespace(index=1),tag,root)
    root.rotation_euler.z=angle
    root.location=np.array(p)-zr(angle)@mug.center
    return root


def wrist(t,s):
    return t.at('Wrist'+side(s))


def park(t,s,high=False):
    """Set the unused hand on the table, or rest it on the near thigh."""
    sh=t.at('Arm'+side(s))
    phase=t.phase
    if t.seated:
        height=.863 if high else .826
        target=vec(s*(.187+.013*np.cos(phase*1.14)),-.309-.009*np.sin(phase),height+.009*np.cos(phase))
        desired=vec(-s*.26,-.958,-.244)
    else:
        target=sh+vec(s*.089,.009*np.cos(phase)-.079,-.42+.01*np.sin(phase))
        desired=vec(-s*.19,.024,-1.)
    t.solve_arm(s,target,roll=-s*46 if t.seated else s*4,twirl=-s*11,direction=desired,
                pole=vec(s*.69,.35,-.68),bend=5.)


def wave(t,s,a=.14,b=.38,c=.78,d=1.09,frequency=2.55,full=False):
    """Bring the hand up in an arc, turn the palm toward the camera, lead with the wrist."""
    tag=side(s)
    u=t.u
    up=pulse(u,a,b,c,d)
    sh=t.at('Arm'+tag)
    cycle=frequency*tau*(u-a)-.13
    swing=np.cos(cycle)
    palmwave=np.cos(cycle-.78)
    start=vec(s*.204,-.328+.009*np.sin(cycle),.851+.006*np.cos(cycle)) if t.seated else sh+[s*.056,-.12,-.39]
    hi=sh+vec(s*(.214+.039*swing),-.136+.031*np.cos(.57*cycle),.219+.023*np.sin(cycle))
    target=cross(start,hi,up)
    target[:,1]-=.114*np.sin(up*pi)
    axis=unit(cross(np.broadcast_to([-s*.31,-1.,-.14],target.shape),vec(s*.391*palmwave,-.224,.934),up))
    roll=deg(s*(-6-8*np.sin(cycle)))
    h=Hand(t.who,s,t.origin,t.F).perform(gesture=True)
    palm=frame(-axis,vec(-s*.95,-.315,.127))+np.zeros_like(t.base)
    R=palm@yr(roll)@h.B
    # Axis when the wrist is near the table is chosen by the elbow swing.
    if full:
        t.solve_arm(s,target,roll=s*(8+32*up),direction=axis,open_hand=True,pole=vec(s*.68,.19,-.653),
                    shoulder=yr(-s*.194*up)@zr(-s*.134*up),twirl=-s*14*up,bend=-1.5*up)
    else:
        t.solve_arm(s,target,palm=R,open_hand=True,pole=vec(s*.68,.19,-.653),
                    shoulder=yr(-s*.194*up)@zr(-s*.134*up),twirl=-s*14*up,bend=-1.5*up)


def react(t,strength=.8,delay=None):
    u=t.u
    k=t.index
    dt=.023*k if delay is None else delay
    b=sweep(u,.027+dt,.29+dt)
    second=pulse(u,.48+dt,.59+dt,.636+dt,.798+dt)
    hop=np.sin(u*32+k*1.96)
    joy=(.47+.156*hop)*b+.236*second
    t.acting(smile=np.clip(.32+.58*b*strength+.14*second,0,1),cheek=.21+.43*b*strength,
             jaw=.075+joy*strength,round=.06+.263*pulse(u,.09+dt,.15+dt,.18+dt,.28+dt),
             wide=.139*pulse(u,.01+dt,.109+dt,.17+dt,.229+dt),
             blink=np.maximum(blink(u,.09+dt,.776+dt,width=.027),.343*second),
             brows=.05+.39*pulse(u,.073+dt,.225+dt,.368+dt,.611+dt)+.053*hop,
             look_x=.1*np.sin(t.phase*1.712),look_up=.031+.08*b,asym=.25*np.sin(t.phase))


def welcome(w,shot,who):
    t=Performance(w,shot,who,'11',lambda u:.01+.176*u)
    k=t.index
    u=t.u
    delay=.027*(k%4)
    s={'Bob':1,'Pony':-1,'Junior':-1,'Senior':1,'Host':1}[who]
    turn=sweep(u,.013+delay,.274+delay)
    react(t,.917,delay)
    if who in ('Bob','Pony'):
        # Their stools turn outwards, clearing the empty chair at the far side.
        t.locate((-s*.672,-.732,0),s*(64.-34.7*turn))
        t.sway(-s*15*turn,-5*turn+2.15*np.sin(u*14+k),s*(4.84*turn+.97*np.cos(u*15)))
        t.head(s*(12-23*turn),1.9+5.47*turn-3*np.sin(u*18+k),(-s*5.14+4.1*np.sin(u*9+k))*turn,0.)
        t.controls['look_x']=s*(.214+.043*turn)
        t.controls['look_up']=.039+.155*turn
        if who=='Bob':
            wave(t,-s,.043,.241,.461,.812,3.27)
        else:
            wave(t,-s,.319,.592,.81,1.082,2.036)
        # The inboard arm drops towards the lap as the body turns.
        leg=t.at('Thigh'+side(s))
        palm=leg+vec(s*.052,-.159+.013*np.cos(t.phase),.112+.006*np.sin(t.phase))
        t.solve_arm(s,palm,direction=[-.33*s,-1.,-.166],roll=-s*71,pole=[s*.42,.52,-.79])
    elif who=='Host':
        t.head(9*turn,6*np.sin(11*u),-2,.24)
        wave(t,s,.199,.512,.76,1.16,2.)
    else:
        t.head(s*(27*turn-7),5.+2.5*np.sin(13*u+k),s*(3.28*turn),.17)
        if who=='Junior':
            wave(t,s,.085,.407,.681,1.172,2.8)
            park(t,-s)
        else:
            park(t,s)
            sh=t.at('Arm'+side(-s))
            point_out=pulse(u,.15,.497,.808,1.206)
            target=vec(-s*(.196+.162*point_out),-.286+.054*point_out,.875+.074*point_out)
            t.solve_arm(-s,target,roll=-s*60*point_out,direction=vec(-s*.819,-.513,.022),
                        open_hand=True,pole=[-s*.65,.181,-.709])
    return t


class Meal:
    def __init__(self,shot,work,preview=False):
        self.shot=shot
        self.s=s=load('11')
        s.frame_end=LENGTH[shot]
        release_cameras(s)
        self.old=set(s.objects)
        self.cam=camera(s,'Story '+shot)
        self.players=Troupe(s,work,preview)
        self.actors=self.players.actors
        for who in RECIPES[shot]:
            t=welcome(work,shot,who)
            self.players.add(t,detail=.62)
        self.new=set(s.objects)-self.old
        self.art=dress(s,self)
        self.head={k:head_pos(a.take) for k,a in self.actors.items()}
        if shot=='03':
            for light in self.art.rims:
                if light.actor.who in ('Bob','Pony'):
                    sign=1 if light.actor.who=='Bob' else -1
                    for obj,arm,e in light.boxes:
                        arm[:]=zr(sign*.46-light.yaw)@arm*.957
                        obj.data.energy=e*.812
            self.welcome_mugs=next((a.take.welcome_mugs for a in self.actors.values()
                                    if hasattr(a.take,'welcome_mugs')),WELCOME_MUGS)
            self.beers=[pour((x,y,.817),a) for x,y,a in self.welcome_mugs]
        s.render.image_settings.compression=12
        s.cycles.diffuse_bounces=2
        s.cycles.max_bounces=5
        s.cycles.seed=1976
        s['glow']=.968
        if preview:
            s.render.use_simplify=True
            s.render.simplify_subdivision_render=1

    def goto(self,i,u):
        self.players.pose(i)
        self.art.pose(i,i)
        shot=self.shot
        self.cam.data.clip_start=.045
        if shot=='03':
            # Dolly past the friends on the near side to the reserved mug.
            if i<73:
                a=(i-1)/71.
                self.cam.data.clip_start=1.34
                point_camera(self.cam,lerp((-.254,-3.671,1.956),(.167,-3.256,1.799),a),
                             (0,-.089,1.093),33.4+1.58*a,5.763,(0,-.466,1.173))
            else:
                a=(i-73)/29.
                point_camera(self.cam,lerp((-.168,-1.604,1.036),(.129,-1.384,1.018),a),
                             (-.01,.331,.881),72.1+3*a,2.65,(0,.311,.876))
    def close(self):self.players.close()
