"""Conform the 36-shot master without transcoding either the picture or music.
No placeholder footage is allowed. An explicitly selected subrange is exported
as an excerpt with its corresponding section of the song.
"""
import argparse, json, subprocess, sys, tempfile, shutil
from pathlib import Path
from score import HERE, CASTING, LENGTH, BOUNDS, TOTAL, IDS, NAMES, FPS, MV
from spool import accepted, digest

# The Casting helpers (including song.py) prepend their own directories.
# Restore the caller's search order so a later Quest import of compare.py
# still resolves to the 36-shot version after the lyrics editor is loaded.
_search_path = sys.path.copy()
try:
    sys.path[:0] = [str(HERE.parent), str(HERE.parent / "study")]
    from song import check_picture, copy_range, subtitle_rows
    from verify import frame_hashes
    from deliver import probe, sound
finally:
    sys.path[:] = _search_path
    del _search_path

FF=['ffmpeg','-nostdin','-v','error','-xerror','-n','-threads','2']
CAST=HERE.parent/'four.mp4'
MUSIC=MV/'kanpai-quest-mv-720p.mp4'
WORDS=MV/'kanpai-lyrics.srt'


def make_list(work,staging,selected):
    replay={}
    frame=0
    for k,n in CASTING.items():
        replay[k]=frame
        frame+=LENGTH[k]
    pairs=[]
    for k in selected:
        if k in CASTING:
            f=staging/(k+'.mp4')
            copy_range(CAST,replay[k],LENGTH[k],f)
            pairs.append((k,f,LENGTH[k]))
        else:
            if len(accepted(work,k))!=LENGTH[k]:raise ValueError(f'Incomplete {k}')
            index=1
            for p in sorted((work/'parts').glob(f'{k}-*.json')):
                d=json.loads(p.read_bytes())
                if d['lo']!=index or d['spp']<10 or d['device'] not in ('cpu','gpu'):
                    raise ValueError('Bad exposure '+str(p))
                src=p.with_suffix('.mp4')
                pairs.append((k,src,d['hi']-d['lo']+1))
                index=d['hi']+1
            if index!=LENGTH[k]+1:raise ValueError('Missing tail')
    return pairs


def caption_time(seconds):
    ms=round(seconds*1000)
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'


def subtitles(folder,selected):
    spans=[]
    tick=0
    for k in selected:
        start,end=BOUNDS[k]
        if spans and start==spans[-1][1]:
            a,_,b=spans[-1]
            spans[-1]=(a,end,b)
        else:spans.append((start,end,tick))
        tick+=LENGTH[k]
    if selected==IDS:return WORDS
    rows=[]
    def parse(x):
        h,m,s=x.split(':')
        return 3600*int(h)+60*int(m)+float(s.replace(',','.'))
    for start,end,offset in spans:
        for stamp,*lines in subtitle_rows(WORDS):
            lo,hi=map(parse,stamp.split(' --> '))
            a,b=max(lo,start/FPS),min(hi,end/FPS)
            if b-a<.18:continue
            dt=(offset-start)/FPS
            rows.append('\n'.join([str(len(rows)+1),f'{caption_time(a+dt)} --> {caption_time(b+dt)}',*lines]))
    if not rows:return None
    dest=folder/'excerpt.srt'
    dest.write_text('\n\n'.join(rows)+'\n\n')
    return dest


def conform(work,dest,selected,master=False):
    if master and selected!=IDS:raise ValueError('A master must include all 36 shots')
    if sorted(set(selected),key=IDS.index)!=selected:raise ValueError('Use the song order')
    total=sum(LENGTH[k] for k in selected)
    if master and total!=TOTAL:raise ValueError('Bad timing')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        root=Path(tmp)
        pairs=make_list(work,root,selected)
        segments=[]
        for j,(k,path,count) in enumerate(pairs):
            link=root/f'p{j:03}.mp4'
            link.symlink_to(path.resolve())
            segments.append(f'file {link.name}\nduration {count/FPS:.4f}\n')
        (root/'segments.txt').write_text(''.join(segments))
        out=root/'print.mp4'
        args=FF+['-f','concat','-i','segments.txt','-i',str(MUSIC)]
        words=subtitles(root,selected)
        if words:args+=['-i',str(words)]
        chapters=[';FFMETADATA1','title=乾杯クエスト | Kanpai Quest']
        marks=[]
        pos=0
        for k in selected:
            end=pos+LENGTH[k]
            title=k+' '+NAMES[IDS.index(k)]
            chapters+=['[CHAPTER]','TIMEBASE=1/25',f'START={pos}',f'END={end}',f'title={title}']
            marks.append((title,pos,end))
            pos=end
        (root/'titles.txt').write_text('\n'.join(chapters)+'\n')
        argmeta=str(2+int(bool(words)))
        args+=['-f','ffmetadata','-i','titles.txt','-map','0:v','-c:v','copy','-map_metadata',argmeta,'-map_chapters',argmeta]
        if master:
            args+=['-map','1:a:0','-c:a','copy']
        else:
            # Exact sample cuts for review. Keep adjacent shots in one span.
            spans=[]
            for k in selected:
                x,y=BOUNDS[k]
                if spans and spans[-1][1]==x:spans[-1]=(spans[-1][0],y)
                else:spans.append((x,y))
            pre=[]
            for j,(x,y) in enumerate(spans):
                t=(y-x)/FPS
                pre.append(f'[1:a]atrim={x/FPS}:{y/FPS},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={t-.022}:d=.021[a{j}]'.replace('d=.021','d=0.021'))
            filters=';'.join(pre)+';'+''.join(f'[a{j}]' for j in range(len(spans)))+f'concat=n={len(spans)}:v=0:a=1[mix]'
            args+=['-filter_complex',filters,'-map','[mix]','-c:a','aac','-b:a','224k']
        if words:
            args+=['-map','2:s:0','-c:s','mov_text','-metadata:s:s:0','language=jpn',
                   '-metadata:s:s:0','handler_name=日本語 · 繁體中文','-disposition:s:0','default']
        args+=['-video_track_timescale','12800','-movflags','+faststart','print.mp4']
        subprocess.run(args,check=True,cwd=root)
        keys=check_picture(out,total)
        chapters=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_chapters','-of','json',str(out)]))['chapters']
        if len(chapters)!=len(marks):raise ValueError('Chapter count')
        for chapter,(title,start,stop) in zip(chapters,marks):
            if (start not in keys or chapter['tags']['title']!=title or abs(float(chapter['start_time'])*FPS-start)>.001
                or abs(float(chapter['end_time'])*FPS-stop)>.001):
                raise ValueError('Chapter error '+title)
        a=next(t for t in probe(out) if t['codec_type']=='audio')
        if a['codec_name']!='aac' or abs(float(a['duration'])-total/FPS)>.002 or float(a['start_time'])!=0.:
            raise ValueError('Sound duration '+a['duration'])
        if master and sound(MUSIC)!=sound(out):raise ValueError('Audio packets changed')
        if words and subtitle_rows(words)!=subtitle_rows(out):raise ValueError('Lyrics changed')
        actual=frame_hashes(out)
        replay=frame_hashes(CAST)
        if len(actual)!=total:raise ValueError('Decode length')
        pos=0
        manifest=[]
        for k,src,n in pairs:
            if k in CASTING:
                lo=sum(LENGTH[j] for j in CASTING if IDS.index(j)<IDS.index(k))
                original=replay[lo:lo+n]
            else:original=frame_hashes(src)
            if actual[pos:pos+n]!=original:raise ValueError(f'Decoded pixels changed in {src}')
            manifest.append({'shot':k,'source':src.name,'frames':n,'start':pos,'sha256':digest(src)})
            pos+=n
        if pos!=total:raise ValueError('Frame mismatch')
        info=dict(frames=total,seconds=total/FPS,shots=selected,master=master,bytes=out.stat().st_size,
                  sha256=digest(out),soundtrack=sound(out),cues=len(subtitle_rows(words)) if words else 0,
                  sources=manifest)
        print(json.dumps({k:v for k,v in info.items() if k!='sources'},ensure_ascii=False))
        shutil.copyfile(out,dest.with_suffix('.partial.mp4'))
        if digest(dest.with_suffix('.partial.mp4'))!=info['sha256']:raise ValueError('File copy failed')
        dest.with_suffix('.partial.mp4').replace(dest)
        dest.with_suffix('.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n')
        return info

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work',type=Path)
    parser.add_argument('dest',type=Path)
    parser.add_argument('--excerpt',nargs='+',choices=IDS)
    args=parser.parse_args()
    conform(args.work.resolve(),args.dest.resolve(),args.excerpt or IDS,not args.excerpt)
