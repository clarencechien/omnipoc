"""Blender entry point. A frame is publishable only after a successful write."""
import json, sys, time, os, argparse, hashlib
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent),str(D.parent/'study')]
import bpy
from score import LENGTH, CASTING, BOUNDS
from studio import shoot

def make(shot,work,preview=False):
    if shot=="30a":
        from doorway import Farewell
        return Farewell(shot,work,preview)
    if shot=="29a":
        from checkout import Register
        return Register(shot,work,preview)
    if shot=="24":
        from morning import Washroom
        return Washroom(shot,work,preview)
    if shot in ("21","28a"):
        from party import Chorus
        return Chorus(shot,work,preview)
    if shot=="20":
        from launch import Wall
        return Wall(shot,work,preview)
    if shot=="18":
        from launch import Break
        return Break(shot,work,preview)
    if shot=="17":
        from launch import Badge
        return Badge(shot,work,preview)
    if shot in ("22","23"):
        from line import Yesterday
        return Yesterday(shot,work,preview)
    if shot=="16":
        from line import RushHour
        return RushHour(shot,work,preview)
    if shot=="15":
        from clinic import Clinic
        return Clinic(shot,work,preview)
    if shot in ('09','10','12','13','26','27','28b','28c'):
        from party import Party
        return Party(shot,work,preview)
    if shot=='25':
        from counter import Sake
        return Sake(shot,work,preview)
    if shot=='08':
        from counter import LastCall
        return LastCall(shot,work,preview)
    if shot=='05':
        from counter import Draft
        return Draft(shot,work,preview)
    if shot=='07':
        from companion import Transfer
        return Transfer(shot,work,preview)
    if shot=='06':
        from workplace import Years
        return Years(shot,work,preview)
    if shot=='04':
        from workplace import Overtime
        return Overtime(shot,work,preview)
    if shot in ('03',):
        from dining import Meal
        return Meal(shot,work,preview)
    if shot=="02":
        from doorway import Arrival
        return Arrival(shot,work,preview)
    if shot in ('01','14','29b','30c'):
        from alley import Alley
        return Alley(shot)
    raise ValueError(shot)

def main():
    a=argparse.ArgumentParser()
    a.add_argument('work',type=Path)
    a.add_argument('shot',choices=sorted(set(LENGTH)-set(CASTING)))
    a.add_argument('--width',type=int,default=1280)
    a.add_argument('--samples',type=int,default=12)
    a.add_argument('--frames',type=int,nargs='+')
    a.add_argument('--gpu',action='store_true')
    a.add_argument('--draft',action='store_true')
    a.add_argument('--out',type=Path)
    a.add_argument('--portrait',choices=['Bob','Pony','Host','Junior','Senior','Lead'])
    args=a.parse_args(sys.argv[sys.argv.index('--')+1:])
    shot=args.shot
    if args.portrait and shot != '03':
        a.error('Use the dining setup for a close insert')
    folder=args.out or (args.work/'portraits'/args.portrait if args.portrait else args.work/'frames'/shot)
    folder.mkdir(parents=True,exist_ok=True)
    frames=args.frames or list(range(1,LENGTH[shot]+1))
    assert frames and all(1<=i<=LENGTH[shot] for i in frames)
    start=time.monotonic()
    if args.portrait:
        from motionlab.reaction import Reaction
        stage=Reaction(args.work,args.portrait,args.draft)
    else:
        stage=make(shot,args.work,args.draft)
    s=stage.s
    if args.gpu:
        from five import device
        device(s)
        s.cycles.use_denoising=False
        from snow_gpu import composite
        import light
        light.photograph=composite
    s.cycles.samples=args.samples
    print('READY',shot,len(s.objects),round(time.monotonic()-start,2),flush=True)
    try:
        for i in frames:
            t=time.monotonic()
            phase=(i-1)/(LENGTH[shot]-1)
            stage.goto(i,phase)
            bpy.context.view_layer.update()
            sub=time.monotonic()-t
            dest=folder/f'{i:04d}.png'
            tmp=dest.with_suffix('.partial.png')
            shoot(s,tmp,args.width,args.width*9//16,denoise=not args.draft or args.samples>=4)
            assert tmp.stat().st_size>512
            tmp.replace(dest)
            row=dict(shot=shot,index=i,master=BOUNDS[shot][0]+i,width=args.width,spp=args.samples,
                     draft=args.draft,device='gpu' if args.gpu else 'cpu',
                     seconds=round(time.monotonic()-t,3),pose=round(sub,3),
                     bytes=dest.stat().st_size,sha256=hashlib.sha256(dest.read_bytes()).hexdigest())
            if args.portrait:row['portrait']=args.portrait
            if hasattr(stage,'players'):
                row['hair']=stage.players.contacts
                if i==frames[0]:
                    row['rigs']={who:a.take.diagnostics for who,a in stage.players.actors.items()}
            meta=dest.with_suffix('.json')
            meta.write_text(json.dumps(row)+'\n')
            print('KFRAME',json.dumps(row),flush=True)
    finally:
        if hasattr(stage,'close'):
            stage.close()
    print('DONE',shot,len(frames),round(time.monotonic()-start,2),flush=True)

if __name__=='__main__':
    main()
