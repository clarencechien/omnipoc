"""Resumable batches. Only checksummed, decoded, full-resolution batches can enter the master."""
import argparse
from pathlib import Path
import hashlib, json, os, subprocess, tempfile
from score import LENGTH, IDS, BOUNDS, CASTING

FF=['ffmpeg','-nostdin','-hide_banner','-v','error','-xerror','-threads','2']


def digest(file):
    with Path(file).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def key(shot,lo,hi):
    if shot in CASTING or shot not in IDS or not (1<=lo<=hi<=LENGTH[shot]):
        raise ValueError((shot,lo,hi))
    return f'{shot}-{lo:03}-{hi:03}'


def chunks(shot,size=48):
    count=LENGTH[shot]
    n=(count+size-1)//size
    return [(1+(i*count)//n,((i+1)*count)//n) for i in range(n)]


def video_check(src,count):
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(src)]))
    v,=info['streams']
    if (v['codec_name'],v['width'],v['height'],v['pix_fmt'],v['avg_frame_rate'],v['time_base'],
        int(v['nb_frames']),float(v['start_time']))!=('h264',1280,720,'yuv420p','25/1','1/12800',count,0.):
        raise ValueError(f'Format mismatch {src}')
    if abs(float(v['duration'])-count/25)>1e-5:raise ValueError('Wrong duration')
    pixels=subprocess.check_output(FF+['-i',str(src),'-vf','scale=96:54:flags=area,format=gray',
                                         '-vsync','0','-f','rawvideo','-'])
    if len(pixels)!=96*54*count:raise ValueError('Bad decoded frame count')
    previous=None
    contrast=[]
    diffs=[]
    for i in range(count):
        q=pixels[i*5184:(i+1)*5184]
        contrast.append(max(q)-min(q))
        if previous is not None:
            diffs.append(round(sum(abs(x-y) for x,y in zip(q,previous))/len(q),4))
        previous=q
    if min(contrast)<9 or (len(diffs)>=3 and max(diffs)<.02):
        raise ValueError(f'Blank or frozen batch {src}')
    return {'minimum_luma_range':min(contrast),'mean_changes':diffs}


def validate_rows(rows,shot,lo,hi,spp,device):
    if len(rows)!=hi-lo+1:raise ValueError('Missing frame reports')
    for j,row in enumerate(rows,lo):
        actual=[row[k] for k in ('shot','index','master','width','spp','draft','device')]
        if actual!=[shot,j,BOUNDS[shot][0]+j,1280,spp,False,device]:
            raise ValueError(f'Wrong shot, position or exposure {actual}')
        if row['seconds']<=0 or row['bytes']<1024 or len(row['sha256'])!=64:
            raise ValueError('Invalid timing or size')


def encode_png(work,shot,lo,hi,spp,device,target):
    frames=work/'frames'/shot
    samples=[]
    for j in range(lo,hi+1):
        src=frames/f'{j:04d}.png'
        meta=json.loads(src.with_suffix('.json').read_bytes())
        if digest(src)!=meta['sha256'] or src.stat().st_size!=meta['bytes']:raise ValueError(src)
        samples.append(meta)
    validate_rows(samples,shot,lo,hi,spp,device)
    count=len(samples)
    subprocess.run(FF+['-n','-framerate','25','-start_number',str(lo),'-i',str(frames/'%04d.png'),
        '-frames:v',str(count),'-an','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1',
        '-c:v','libx264','-threads','4','-preset','medium','-crf','15.8','-g','48','-level:v','3.1',
        '-color_range','tv','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
        '-maxrate','6300k','-bufsize','3800k','-video_track_timescale','12800','-movflags','+faststart',
        str(target)],check=True)
    return dict(id=key(shot,lo,hi),shot=shot,lo=lo,hi=hi,spp=spp,device=device,frames=samples,
                bytes=target.stat().st_size,sha256=digest(target))


def check(src,meta,shot,lo,hi,spp,device):
    if meta['id']!=key(shot,lo,hi) or (meta['shot'],meta['lo'],meta['hi'],meta['spp'],meta['device'])!=(shot,lo,hi,spp,device):
        raise ValueError('Wrong segment')
    if meta['bytes']!=src.stat().st_size or digest(src)!=meta['sha256']:raise ValueError(src)
    validate_rows(meta['frames'],shot,lo,hi,spp,device)
    return video_check(src,hi-lo+1)


def install(work,src,meta,shot,lo,hi,spp,device):
    name=key(shot,lo,hi)
    dest=work/'parts'/f'{name}.mp4'
    data=dest.with_suffix('.json')
    if dest.exists() or data.exists():raise FileExistsError(dest)
    meta['decode']=check(src,meta,shot,lo,hi,spp,device)
    src.with_suffix('.json').write_text(json.dumps(meta,indent=2)+'\n')
    src.replace(dest)
    src.with_suffix('.json').replace(data)
    return dict(saved=name,bytes=meta['bytes'],sha256=meta['sha256'])


def accepted(work,shot,deep=False):
    seen={}
    for path in sorted((work/'parts').glob(f'{shot}-*.json')):
        meta=json.loads(path.read_bytes())
        lo,hi=meta['lo'],meta['hi']
        src=path.with_suffix('.mp4')
        if key(shot,lo,hi)!=path.stem or not src.exists() or digest(src)!=meta['sha256']:
            raise ValueError(path)
        if deep:check(src,meta,shot,lo,hi,meta['spp'],meta['device'])
        validate_rows(meta['frames'],shot,lo,hi,meta['spp'],meta['device'])
        for i in range(lo,hi+1):
            if i in seen:raise ValueError('Overlapping batches')
            seen[i]=meta['device']
    return seen


def report(work):
    completed={}
    device={'cpu':0,'gpu':0,'casting':0}
    for shot in IDS:
        if shot in CASTING:
            device['casting']+=LENGTH[shot]
            completed[shot]=LENGTH[shot]
            continue
        done=accepted(work,shot)
        if done:completed[shot]=len(done)
        for v in done.values():device[v]+=1
    return dict(closed=[k for k,n in completed.items() if n==LENGTH[k]],frames=completed,
                count=sum(device.values()),devices=device)


def main():
    a=argparse.ArgumentParser()
    a.add_argument('cmd',choices=('encode','verify','status'))
    a.add_argument('work',type=Path)
    a.add_argument('shot',nargs='?',choices=IDS)
    a.add_argument('--samples',type=int)
    a.add_argument('--ready',action='store_true')
    args=a.parse_args()
    w=args.work.resolve()
    (w/'parts').mkdir(parents=True,exist_ok=True)
    if args.cmd=='encode':
        assert args.shot and args.samples
        ready=accepted(w,args.shot)
        for lo,hi in chunks(args.shot):
            if all(j in ready for j in range(lo,hi+1)):continue
            if any(j in ready for j in range(lo,hi+1)):raise ValueError('Partial overlap')
            if args.ready and not (w/'frames'/args.shot/f'{hi:04d}.json').exists():continue
            with tempfile.TemporaryDirectory(dir=w/'parts') as d:
                src=Path(d)/'new.mp4'
                meta=encode_png(w,args.shot,lo,hi,args.samples,'cpu',src)
                print(install(w,src,meta,args.shot,lo,hi,args.samples,'cpu'),flush=True)
    elif args.cmd=='verify':
        for k in [args.shot] if args.shot else IDS:
            if k not in CASTING:
                print(k,len(accepted(w,k,True)),LENGTH[k])
    print(json.dumps(report(w),ensure_ascii=False))

if __name__=='__main__':
    main()
