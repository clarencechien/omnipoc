"""Check the animated skeleton and prop paths without staging meshes or paying for a GPU.

blender -b --factory-startup --python-exit-code 1 -P rehearse.py -- WORK REPORT [SHOT ...]
"""
import argparse
from collections import defaultdict
import contextlib
import io
import json
from pathlib import Path
import sys
import numpy as np

D=Path(__file__).resolve().parent
sys.path[:0]=list(map(str,(D,D.parent,D.parent/'study')))
from score import LENGTH, CASTING
from joints import angle, length, T
import celebrate as c
import clinic, commute, counter, dining, doorway, finale, gait, gestures, vanity, workday, workplace

TOAST=('Lead','Junior','Senior','Bob','Pony','Host')
COVERED=set(LENGTH)-set(CASTING)-{'01','14','29b','30c'}


def cast(w,shot):
    plans={
        '02':doorway.arrival,'04':workplace.overtime,'05':counter.tap_action,
        '06':gait.steady,'07':gestures.delegate,'08':counter.midnight,
        '16':commute.morning,'22':commute.last_train,'23':commute.riverwalk,
        '24':vanity.silver,'25':counter.decant,
    }
    if shot in plans:
        yield plans[shot](w)
    elif shot=='03':
        for name in dining.RECIPES[shot]:yield dining.welcome(w,shot,name)
    elif shot=='15':
        for name in ('Lead','Senior'):yield clinic.consultation(w,name)
    elif shot=='17':
        yield workday.lead_in(w)
        for name in ('Junior','Pony'):yield workday.partner(w,name)
    elif shot=='18':
        yield workday.coffee(w)
        yield workday.hurry(w)
    elif shot=='20':
        yield from workday.team(w)
    elif shot in ('21','28a','29a','30a'):
        for name in TOAST:
            if shot=='30a' and name=='Host':continue
            if shot=='29a' and name=='Senior':continue
            yield {'21':finale.jump,'28a':finale.reprise,'29a':finale.till,'30a':gait.homeward}[shot](w,name)
    else:
        if shot=='09':yield c.captain(w)
        elif shot in ('10','26','27'):yield c.birthday(w,shot)
        elif shot in ('12','28b'):yield c.encore(w,shot)
        elif shot in ('13','28c'):yield c.sip(w,shot)
        else:raise ValueError(shot)
        for name in ('Junior','Senior')+(('Bob','Pony') if shot=='27' else ()):
            yield c.neighbours(w,shot,name)
        if shot=='10':yield c.delivery(w)


def extremum(a):
    n=int(np.argmax(a))
    return {'peak':round(float(a[n]),4),'frame':n+1}


def check(t,shot):
    if t.shot!=shot or t.F!=LENGTH[shot]:raise ValueError((shot,t.who,t.shot,t.F))
    t.audit()
    result=t.diagnostics.copy()
    wrists={}
    for side in ('.L','.R'):
        w=t.at('Wrist'+side)
        arm=w-t.at('Forearm'+side)
        palm=t.at('Wrist'+side,1)-w
        wrists[side]=extremum(np.rad2deg(angle(arm,palm)))
    result['wrist_degrees']=wrists
    # Compare adjacent frames in world space, including body turns.
    tip=[t.world_at(f'Finger.{digit}.3'+s,1) for digit in range(1,6) for s in ('.L','.R')]
    dist=length(np.diff(np.stack(tip,1),axis=0)).max(axis=1)
    result['finger_speed_mps']=extremum(np.r_[0.,dist*25])
    result['head_speed_mps']=extremum(np.r_[0.,length(np.diff(t.world_at('Skull',1),axis=0))*25])
    for k,m in {'root':t.world,**t.props}.items():
        if m.shape!=(t.F,4,4) or not np.isfinite(m).all():
            raise ValueError((shot,t.who,k,'matrix'))
        r=m[:,:3,:3]
        if np.max(abs(T(r)@r-np.eye(3)))>1e-5 or np.min(np.linalg.det(r))<.99999:
            raise ValueError((shot,t.who,k,'scale or reflection'))
    for key,v in t.controls.items():
        if len(v)!=t.F or not np.isfinite(v).all():
            raise ValueError((shot,t.who,key,'facial channel'))
    if hasattr(t,'clap_gap'):
        result['clap_min_mm']=round(float(t.clap_gap.min()*1000),3)
    if hasattr(t,'hit_error'):
        i=int(np.argmax(t.hit))
        result['palm_plane_mm']=round(float(t.hit_error[i]*1000),3)
    return result


def rehearse(w,dest,shots):
    report=defaultdict(dict)
    for shot in shots:
        with contextlib.redirect_stdout(io.StringIO()):
            for t in cast(w,shot):
                if t.who in report[shot]:raise ValueError(('duplicate actor',shot,t.who))
                report[shot][t.who]=check(t,shot)
        for name,r in report[shot].items():
            turn=max(r['peaks'].values(),key=lambda x:x['degrees'])
            wrist=max(r['wrist_degrees'].values(),key=lambda x:x['peak'])
            if turn['degrees']>19 or wrist['peak']>40:
                print('REVIEW',shot,name,'turn',turn['bone'],turn['degrees'],turn['ending_at'],'wrist',wrist,flush=True)
        print('REHEARSED',shot,len(report[shot]),flush=True)
    dest.write_text(json.dumps(report,indent=2,allow_nan=False,sort_keys=True)+'\n')
    print('CHECKED',len(report),'shots',sum(len(v) for v in report.values()),'performances',
          sum(LENGTH[k]*len(v) for k,v in report.items()),'character frames')


if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('work',type=Path)
    a.add_argument('report',type=Path)
    a.add_argument('shots',nargs='*')
    args=a.parse_args(sys.argv[sys.argv.index('--')+1:])
    rehearse(args.work,args.report,args.shots or sorted(COVERED))
