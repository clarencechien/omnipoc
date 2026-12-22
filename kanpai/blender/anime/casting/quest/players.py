"""Retarget the Casting motion library in rigid local coordinates.

Rotations are re-orthonormalized after time remapping. Each child joint is
reconstructed from its parent rather than interpolating world positions.
"""
import sys, os, time, gc, json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from blocks import panels
from joints import (frame, point, rigid, mul, T, aim, angle, length, partial,
                    xr, yr, zr, vec, triangle, around, unit, smooth, lowpass)
from blocking import Take
from bones import side
from handpose import Hand
from score import LENGTH

deg=np.deg2rad


def track(nodes,u):
    from duet import curve
    return curve(nodes,u)


def sweep(u,a,b):
    return smooth((u-a)/(b-a))


def pulse(u,a,b,c,d):
    return sweep(u,a,b)*sweep(u,d,c)


def blink(u,*spots,width=.034):
    return np.maximum.reduce([pulse(u,x-width,x-.003,x+.004,x+width*1.27) for x in spots])


def cross(a,b,v):
    x,y=np.asarray(a),np.asarray(b)
    q=np.asarray(v)
    if q.ndim:q=q.reshape(-1,*([1]*(max(x.ndim,y.ndim)-1)))
    return x+q*(y-x)


def retime(a,v):
    p=np.clip(v,0,1)*(len(a)-1)
    i=np.minimum(p.astype(int),len(a)-2)
    return cross(a[i],a[i+1],p-i)


def ortho(q):return frame(q[...,1],q[...,2])


def sample_rigid(a,v):
    m=retime(a,v)
    return rigid(ortho(m[:,:3,:3]),m[:,:3,3])


class Performance(Take):
    def __init__(self,work,shot,who,origin,action=None,keep=False):
        super().__init__(work/'motion',origin,who)
        self.origin=origin
        self.shot=shot
        self.F=self.output=n=LENGTH[shot]
        self.base=np.broadcast_to(np.eye(3),(n,3,3))
        self.t=np.arange(n)/25.
        self.u=u=np.linspace(0.,1.,n)
        v=u if action is None else (action(u) if callable(action) else track(action,u))
        self.world=sample_rigid(self.world,v)
        self.R={k:ortho(retime(a,v)) for k,a in self.R.items()}
        self.controls={k:retime(a,v) for k,a in self.controls.items()}
        self.props={k:sample_rigid(a,v) for k,a in self.props.items()} if keep else {}
        self.lift=retime(self.lift,v)
        self.phase=1.821*self.index+2.62*self.t
        root=retime(self.at('Pelvis'),v)
        self.D={}
        self.place('Pelvis',self.R['Pelvis'],root)
        for k in self.parents:
            if k!='Pelvis':self.place(k,self.R[k])
        self.solve_log={}
        self.free_hands=set()
        self.vocal=0.

    def locate(self,p,heading=0):
        self.world=np.broadcast_to(rigid(zr(deg(heading)),p),(self.F,4,4)).copy()

    def world_at(self,k,j=0):
        return point(self.world,self.at(k,j))

    def head(self,yaw=0,pitch=0,roll=0,base_weight=.32):
        a,b,c=[deg(np.broadcast_to(x,(self.F,))) for x in (yaw,pitch,roll)]
        # Positive pitch is up. Follow the chest with the base of the neck.
        for bone,f in [('Neck',.38),('Skull',1.)]:
            delta=self.R[bone]@T(self.R['Chest'])
            r=self.R['Chest']@zr(a*f)@xr(-b*f)@yr(c*f)
            if base_weight:r=partial(delta,base_weight)@r
            self.place(bone,r)

    def acting(self,**channels):
        for name,a in channels.items():
            if name not in self.controls:raise KeyError(name)
            low=-1. if name in ('brows','look_up','look_x','asym') else 0.
            self.controls[name]=np.clip(np.broadcast_to(a,(self.F,)).astype(float),low,1.)

    def sway(self,yaw=0,pitch=0,roll=0,offset=None):
        a,b,c=[deg(np.broadcast_to(x,(self.F,))) for x in (yaw,pitch,roll)]
        lift=np.zeros((self.F,3)) if offset is None else np.broadcast_to(offset,(self.F,3))
        self.place('Pelvis',self.R['Pelvis'],self.at('Pelvis')+lift)
        for k in self.parents:
            if k=='Pelvis':continue
            if k.startswith(('Thigh','Shin','Foot','Toe')):
                self.place(k,self.R[k]);continue
            f=.49 if k=='Lumbar' else 1.
            self.place(k,zr(a*f)@xr(b*f)@yr(c*f)@self.R[k])

    def solve_arm(self,s,target,*,roll=0.,direction=None,open_hand=False,amount=1.,pole=None,shoulder=None,
                  palm=None,twirl=0.,bend=None,hand_map=None,arc=0.):
        tag=side(s)
        upper,fore,twist,wrist=[name+tag for name in ('Arm','Forearm','Twist','Wrist')]
        n=self.F
        original=self.at(wrist)
        old={k:self.R[k] for k in self.R if k.endswith(tag)}
        gain=np.broadcast_to(amount,(n,))
        if shoulder is not None:
            name='Clavicle'+tag
            self.place(name,shoulder@self.R[name])
        root=self.joint(upper)
        tar=cross(original,np.broadcast_to(target,root.shape),gain)
        tar[:,1]-=arc*np.sin(gain*np.pi)
        if pole is None:pole=vec(s*.57,.462,-1.)
        el,w=triangle(root,tar,self.L(upper),self.L(fore)+self.L(twist),np.asarray(pole),straight=.989,flex=.265)
        top,low=el-root,w-el
        a=aim(self.bone(upper),top)
        a=around(top,deg(twirl))@a
        u=unit(low)
        f=aim(mul(a,self.bone(fore)),low)@a
        if palm is None:
            palm=around(u,deg(roll))@f
            if direction is not None:
                dest=unit(np.broadcast_to(direction,(n,3)))
                palm=aim(mul(palm,self.bone(wrist)),dest)@palm
        palm=ortho(cross(old[wrist],palm,gain))
        if not hand_map:
            # The hand should follow a lifting forearm even as we blend away from
            # the gait. Keep the angle within a relaxed extended-wrist range.
            current=mul(palm,self.bone(wrist))
            error=angle(current,u)
            gain_limit=np.maximum(0.,1.-deg(34)/np.maximum(error,1e-5))
            palm=partial(aim(current,u),gain_limit)@palm
        from joints import twist as torsion
        swivel=lowpass(np.unwrap(torsion(f,palm,low)),2)
        swivel-=2*np.pi*round(float(np.median(swivel))/(2*np.pi))
        swivel=np.clip(swivel,-2.32,2.32)
        self.place(upper,a)
        self.place(fore,around(u,swivel*.29)@f)
        self.place(twist,around(u,swivel*.88)@f)
        self.place(wrist,palm)
        if hand_map:
            for k,r in hand_map.items():
                if k!=wrist:self.place(k,r)
        else:
            # Measured finger animation relative to the wrist survives the IK correction.
            if tag in self.props:del self.props[tag]
            hand=Hand(self.who,s,self.shot if open_hand and self.origin!="30b" else self.origin,n).perform(gesture=open_hand)
            r=hand.rotations()
            for k,v in r.items():
                if k==wrist:continue
                local=T(r[wrist])@v
                if bend is not None:
                    digit,joint=map(int,k.split('.')[1:3])
                    if digit>1:local=yr(s*deg(bend)*(.54,1.04,1.52)[joint-1])@local
                before=T(old[wrist])@old[k]
                self.place(k,palm@ortho(cross(before,local,gain)))
        self.solve_log[tag]=dict(peak_target_error_mm=round(float(length(self.at(wrist)-tar).max()*1000),2),
                                 elbow_deg=np.round(np.rad2deg([angle(top,low).min(),angle(top,low).max()]),1).tolist(),
                                 peak_wrist_deg=round(float(np.rad2deg(angle(low,self.at(wrist,1)-self.at(wrist))).max()),1))
        self.free_hands.add(tag)

    def amber(self,s,center,rotation,pole=None):
        """Solve a handle in authored prop space, preserving all 15 phalanges."""
        h=Hand(self.who,s,self.origin,self.F).perform(holding=True)
        tag=side(s)
        wrist='Wrist'+tag
        r=np.broadcast_to(rotation,(self.F,3,3))
        ctr=np.broadcast_to(center,(self.F,3))
        palm={k:r@v for k,v in h.rotations().items()}
        target=ctr+mul(r,h.off)
        self.solve_arm(s,target,pole=pole,palm=palm[wrist],hand_map=palm)
        # Move the post if the shoulder cannot supply the requested reach.
        self.props[tag]=rigid(r,ctr+self.at(wrist)-target)

    def audit(self):
        err=0.
        for k,parent in self.parents.items():
            if parent:
                err=max(err,float(np.max(length(self.at(k)-self.joint(k)))))
            if not np.isfinite(self.D[k]).all():raise ValueError(k)
            if np.max(abs(np.linalg.det(self.R[k])-1.))>1.e-5:raise ValueError(k)
        if err>1.e-6:raise ValueError(('Broken joint',self.who,err))
        # Full matrix displacement includes roll about an otherwise motionless bone.
        peaks={}
        for k in self.R:
            if k.startswith(('Thigh','Shin','Foot','Toe')) and self.seated: continue
            orient=self.world[:,:3,:3]@self.R[k]
            change=T(orient[:-1])@orient[1:]
            delta=np.rad2deg(np.arccos(np.clip(.5*(np.trace(change,axis1=1,axis2=2)-1),-1,1)))
            peak=int(np.argmax(delta))
            group='Finger' if k.startswith('Finger') else k.split('.')[0]
            if group not in peaks or delta[peak]>peaks[group]['degrees']:
                peaks[group]=dict(bone=k,degrees=round(float(delta[peak]),3),ending_at=peak+2)
        self.diagnostics=dict(join_error_mm=round(err*1e3,7),solves=self.solve_log,peaks=peaks)
        print('RIG',self.shot,self.who,round(err*1000,6),self.solve_log,flush=True)
        for group,row in peaks.items():
            if row['degrees']>19.:print('ROTATION',self.shot,self.who,row,flush=True)


class Troupe:
    """Construction and simulation. Preview skips only the two dynamics passes."""
    def __init__(self,s,work,preview=False):
        self.s=s
        self.work=work
        self.preview=preview
        self.actors={}
        self.hair=[]
        self.prepared={}
        self.pool=ThreadPoolExecutor(max_workers=5)

    def add(self,t,*,winter=False,hair=True,drape=True,detail=1.,sleeve=False,drinks=True,wardrobe=None):
        import bpy
        from actor import Actor
        from performer import bake,check
        from drape import costume
        from wisp import Hair
        if np.any(t.vocal):
            from vowels import perform
            perform(t,t.vocal)
        t.audit()
        if hasattr(t,'singing'):t.diagnostics['singing']=t.singing
        then=time.monotonic()
        a=Actor(t.who,detail=0 if self.preview else detail,shot='30b' if winter else t.shot)
        if wardrobe is not None:
            a.setup(parts=('skin',))
            wardrobe(a)
            a.setup(parts=('face','groom'))
        elif sleeve:
            a.setup(parts=('skin','clothes'))
            hair=False
        else:
            a.setup()
        bake(a,t,props=drinks)
        if drape and not self.preview:costume(self.s,a,self.work)
        if winter:
            from winter import scarf
            scarf(a,self.work)
        if hair and not self.preview:
            self.hair.append(Hair(a,self.work))
        check(self.s,a,[1,t.F//2,t.F])
        self.actors[t.who]=a
        gc.collect()
        print('CAST',t.shot,t.who,round(time.monotonic()-then,2),flush=True)
        return a

    def pose(self,i):
        requests=[self.prepared.pop((h,i),None) or self.pool.submit(h.prepare,i) for h in self.hair]
        self.s.frame_set(i)
        self.contacts={}
        for h,r in zip(self.hair,requests):
            self.contacts[h.a.who]=h.pose(i,r.result())
        if self.hair and i<self.s.frame_end:
            for h in self.hair:
                self.prepared[h,i+1]=self.pool.submit(h.prepare,i+1)
    def close(self):
        self.pool.shutdown(wait=True)
        for h in self.hair:h.dump()
