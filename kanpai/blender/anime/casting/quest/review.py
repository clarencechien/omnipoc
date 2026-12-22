"""Read back accepted batches. No local paths, cloud object IDs or credentials in the summary."""
import argparse, json, statistics, subprocess, tempfile
from pathlib import Path
from spool import FF, accepted, digest, report
from score import LENGTH, CASTING, IDS, NAMES, BOUNDS, TOTAL, FPS


def check(w,k,deep=False):
    info=dict(shot=k,title=NAMES[IDS.index(k)],span=BOUNDS[k],length=LENGTH[k])
    if k in CASTING:
        return dict(**info,accepted=LENGTH[k],device='casting',reference='../quality.json')
    values=accepted(w,k,deep)
    if not values:return dict(**info,accepted=0)
    data=[json.loads(x.read_bytes()) for x in sorted((w/'parts').glob(f'{k}-*.json'))]
    frames=[row for block in data for row in block['frames']]
    rigs=[row['rigs'] for row in frames if row.get('rigs')]
    hair=[(row['index'],name,h) for row in frames for name,h in row.get('hair',{}).items()]
    def timing(field):
        return {dev:round(statistics.mean(f[field] for f in frames if f['device']==dev),3)
                for dev in set(values.values())}
    return dict(**info,accepted=len(values),device='+'.join(sorted(set(values.values()))),
                samples=sorted(set(f['spp'] for f in frames)),seconds_per_frame=timing('seconds'),
                pose_seconds=timing('pose'),character_frames_tested=len(hair),
                peak_hair_overlap_um=max((v['peak_after_um'] for i,name,v in hair),default=None),
                hair_residuals=[(i,name,v['after'],v['peak_after_um']) for i,name,v in hair if v['after']],
                rig_reports=rigs,parts=[dict(id=b['id'],bytes=b['bytes'],sha256=b['sha256']) for b in data])


def report_all(w,dest,deep=False):
    output=[check(w,k,deep) for k in IDS]
    totals=report(w)
    assert totals['count']==sum(row['accepted'] for row in output)
    payload=dict(fps=FPS,width=1280,height=720,total=TOTAL,summary=totals,decode_check=deep,shots=output)
    if dest:
        dest.parent.mkdir(exist_ok=True,parents=True)
        dest.write_text(json.dumps(payload,indent=2,ensure_ascii=False)+'\n')
    return payload


def contact(w,k,dest,ticks=None,cols=3,width=416):
    if k in CASTING or len(accepted(w,k))!=LENGTH[k]:raise ValueError(k)
    with tempfile.TemporaryDirectory(dir=w) as d:
        folder=Path(d)
        rows=[]
        for j,p in enumerate(sorted((w/'parts').glob(f'{k}-*.mp4'))):
            name=f'{j:03}.mp4'
            (folder/name).symlink_to(p.resolve())
            rows.append(f'file {name}')
        (folder/'list.txt').write_text('\n'.join(rows)+'\n')
        if not ticks:
            ticks=[round(i*(LENGTH[k]-1)/(cols*2-1))+1 for i in range(cols*2)]
        if not all(1<=i<=LENGTH[k] for i in ticks):raise ValueError(ticks)
        which='+'.join(f'eq(n\\,{n-1})' for n in ticks)
        filt=f'select={which},scale={width}:-2:flags=lanczos,tile={cols}x{(len(ticks)+cols-1)//cols}:padding=2:color=0x181924'
        dest.parent.mkdir(exist_ok=True,parents=True)
        subprocess.run(FF+['-f','concat','-i','list.txt','-frames:v','1','-vf',filt,
                           '-q:v','2','-y',str(dest.resolve())],check=True,cwd=folder)


if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('work',type=Path)
    arg.add_argument('shot',nargs='?',choices=IDS)
    arg.add_argument('--deep',action='store_true')
    arg.add_argument('--save',type=Path)
    arg.add_argument('--image',type=Path)
    arg.add_argument('--frames',type=int,nargs='+')
    arg.add_argument('--cols',type=int,default=3)
    arg.add_argument('--width',type=int,default=416)
    cmd=arg.parse_args()
    w=cmd.work.resolve()
    if cmd.shot:
        d=check(w,cmd.shot,cmd.deep)
        print(json.dumps({k:v for k,v in d.items() if k not in ('parts','rig_reports','hair_residuals')},ensure_ascii=False))
        if cmd.save:cmd.save.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
        if cmd.image:contact(w,cmd.shot,cmd.image,cmd.frames,cmd.cols,cmd.width)
    else:
        print(json.dumps(report_all(w,cmd.save,cmd.deep)['summary']))
