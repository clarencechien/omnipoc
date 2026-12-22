"""Local alignment of annotated syllables to the edited audio.

The bilingual captions give phrase bounds. The transcription and held notes below
supply rhythm. Spectral onsets in the centre of the stereo mix refine the bounds
under an order and duration constraint. This is an estimate from a mixed track.
"""
from pathlib import Path
import re,sys,subprocess
import json
import numpy as np
from score import HERE,MV,FPS,BOUNDS,TOTAL

# : extends a note; q is a short stop; a dot gives the singer room to breathe.
# Only lines with visible singing need new cues. Lines 17,18,31,32,55 and
# the snowy walk already have the Casting lip keys in the source performances.
READINGS={
4:'za n gyo o ki ri a ge . mu ka u i ki tsu ke:',
7:'mu ka shi wa hi to ri de . ze n bu ka ka e ta so ro',
8:'i ma ja shi ki o to ru . ge n ba no pu ro:',
9:'ta su ku o ki za n de . wa ta su da ke no fu ro:',
10:'ne te ru a i da wa e: a i ga ya ki n de do u zo',
11:'ka i gi wa mi ji ka ku . ha n da n wa ha ya ku',
12:'de mo no mi ka i da ke wa o wa ri ga o so ku',
13:'ma ru na ge ja na i ze . ko re wa sa i ha i',
14:'ma ka se ta bu n da ke . hi ro ga ru se ka i',
15:'ro u so ku no ka zu wa . mo: ka zo e na i::',
16:'ke i ke n chi da ke ga: . fu e te i ku ka ra:::',
19:'shu: de n na n te: . ki ni shi na i::',
20:'re be ru a q pu . mo: i q pa i::',
21:'to shi o ka sa ne te: . a ji ga de ru::',
22:'ha q pi: ba: su de: tu: mi: . ma ta ta bi ni de ru::',
23:'ke n ko: shi n da n . su: chi ni bi bi ru:',
24:'de mo ko: ki shi n da ke wa . i ma mo no bi ru',
25:'ro: ga n ja na i ze . mi te ru no wa mi ra i',
26:'me sa ki no ka chi ma ke . mo o kyo: mi na i',
27:'ko shi wa o mo i ga . fu q to wa: ku wa ka ru i',
28:'ka ta ga ki yo ri mo . na ka mi de ka ta ri ta i',
29:'wa ka te no i ki o i . ma bu shi i ke do',
30:'ko q chi wa ju ku se: . vi n te: ji no ko do:',
33:'hi to ri ja to do ka na i . bo su mo ta o se ru',
34:'da ka ra ko n ya wa . ze n i n ni sa sa ge ru',
35:'ka n pa i . ka n pa i',
36:'mo o i q pa i . mo o i q pa i',
37:'yo n ju: da i::::: .:: sa i ko::::::::::',
38:'shu: de n no be ru ga . to o ku de na ru',
39:'a se ra na i no wa . yo yu u ga a ru',
40:'no ri o ku re ta q te . a ru ke ba i i',
41:'to o ma wa ri no mi chi mo . ya ke i ga ki re i',
42:'shi ra ga i q po n . mi tsu ke ta a sa mo',
43:'so re mo ku n sho: . wa ru ku na i ka mo',
46:'ke: ki no hi o ke su . so no ma e ni:::',
47:'ne ga i wa hi to tsu: . ra i ne n mo ko ko ni:::',
48:'ro u so ku no ka zu wa . mo: ka zo e na i::',
49:'ke i ke n chi da ke ga: . fu e te i ku ka ra:::',
50:'ka n pa i . ha q pi: ba: su de: tu: mi:',
51:'ko n ya no shu ya ku wa . ko no o re ni:',
52:'shu: de n na n te: . ki ni shi na i::',
53:'re be ru a q pu . mo: i q pa i:',
54:'to shi o ka sa ne te . a ji ga de ru::',
56:'go chi so: sa ma:::: . ma ta ra i ne n::::',
57:'q te . ta n jo: bi na no ni . ka i ke: wa o re ka yo::'
}


def captions():
    times={}
    for text in (MV/'kanpai-lyrics.srt').read_text().split('\n\n'):
        row=text.strip().splitlines()
        if not row:continue
        start,end=[int(m)*60+int(s)+int(f)/1000 for m,s,f in re.findall(r'00:(\d\d):(\d\d),(\d\d\d)',row[1])]
        times[int(row[0])]=(start,end)
    assert len(times)==57
    return times


def measure():
    from scipy.ndimage import gaussian_filter1d,median_filter
    # Work at 100 measurements/s to avoid constraining placement to a whole frame.
    path=MV/'kanpai-quest-mv-720p.mp4'
    data=subprocess.check_output(['ffmpeg','-nostdin','-loglevel','error','-i',str(path),'-map','0:a:0',
                                  '-ac','2','-ar','16000','-f','f32le','pipe:1'])
    pcm=np.frombuffer(data,'<f4').reshape(-1,2)
    assert abs(len(pcm)/16000-TOTAL/FPS)<.06
    mid=(pcm[:,0]+pcm[:,1])*.5
    side=(pcm[:,0]-pcm[:,1])*.5
    win=np.hanning(640)
    valid=np.fft.rfftfreq(640,1/16000)
    def spectrum(x):
        frames=np.lib.stride_tricks.sliding_window_view(np.pad(x,320),len(win))[::160]
        return np.concatenate([np.abs(np.fft.rfft(q*win,axis=1)).astype('f') for q in np.array_split(frames,60)])
    mid=np.maximum(.022,spectrum(mid)-.938*spectrum(side))
    good=(valid>160)&(valid<3950)
    a=np.log1p(mid[:,good]*1.42)
    stronger=np.maximum(a[3:]-a[:-3],0.).mean(1)
    weaker=np.maximum(a[:-3]-a[3:],0.).mean(1)
    diff=np.pad(stronger+.234*weaker,(1,2))
    turn=gaussian_filter1d(diff,1.26)
    ratio=np.maximum(0.,(turn-median_filter(turn,61))/(.019+gaussian_filter1d(turn,76)))
    voice=gaussian_filter1d(a.mean(1),2.)
    return np.minimum(2.,ratio),np.clip(voice/(.001+gaussian_filter1d(voice,121)),.31,1.2)


def align(tokens,start,end,turn):
    # Each token owns at least two 10ms cells. The score is monotone so closure
    # targets do not swap order in fast runs of Japanese morae.
    cost=[]
    for v in tokens:
        piece=v.strip(':')
        weight=.69 if piece in ('.','q','n') else 1.
        cost.append(weight+v.count(':')*.89)
    steps=np.asarray(cost)/sum(cost)*(end-start)
    anchor=np.r_[start,start+np.cumsum(steps)]
    candidates=[[start]]
    for j,x in enumerate(anchor[1:-1],1):
        width=int(np.clip(.56*(steps[j]+steps[j-1]),4.,12.))
        candidates.append(np.arange(int(x)-width,int(x)+width+1))
    candidates.append([end])
    penalties=[np.zeros(1)]
    prev=[]
    for j in range(1,len(candidates)):
        x=np.asarray(candidates[j])
        y=np.asarray(candidates[j-1])
        d=x[:,None]-y[None,:]
        rate=np.maximum(2.9,steps[j-1]*.417)
        energy=penalties[-1]+.61*((d-steps[j-1])/rate)**2+np.where(d>=3,0.,1.e6)
        best=energy.min(1)+.63*((x-anchor[j])/5.9)**2-turn[x]*1.23
        penalties.append(best)
        prev.append(energy.argmin(1))
    indices=[0]
    for p in reversed(prev):indices.append(int(p[indices[-1]]))
    onset=np.array([c[i] for c,i in zip(candidates,reversed(indices))])
    assert min(np.diff(onset))>=3
    return onset


def score():
    turn,power=measure()
    times=captions()
    notes=[]
    for line,text in READINGS.items():
        lo,hi=[round(t*100) for t in times[line]]
        tokens=text.split()
        marks=align(tokens,lo,hi,turn)
        for token,x,y in zip(tokens,marks,marks[1:]):
            phon=token.replace(':','')
            v={'n':'N','q':'T','.':'rest'}.get(phon,phon[-1].upper())
            if phon[0] in 'mpb':
                lead=max(3,min(6,int((y-x)*.348)))
                notes.append([int(x)-1,'P',line])
                x+=lead
            if phon.startswith('f'):
                notes.append([int(x),'F',line])
                x+=3
            notes.append([int(x),v,line])
        notes.append([hi,'rest',line])
    notes.sort(key=lambda x:x[0])
    assert all(0<=x<100*TOTAL/FPS for x,_,_ in notes)
    envelope=np.interp(np.arange(TOTAL)*4,np.arange(len(power)),power)
    return dict(timebase=100,cues=notes,envelope=np.round(envelope,3).tolist())


def perform(t,strength):
    """Layer on the jaw and lip targets where the performance calls for singing."""
    from voice import VISEMES
    if np.isscalar(strength) and strength==0:return
    data=json.loads((HERE/'vowels.json').read_text())
    idx=np.arange(t.F)+BOUNDS[t.shot][0]
    time=idx*4
    envelope=np.asarray(data['envelope'])[idx]
    notes=data['cues']
    stamps=np.array([row[0] for row in notes])
    shapes=np.array([VISEMES[row[1]] for row in notes])
    cur=np.clip(np.searchsorted(stamps,time,side='right')-1,0,len(notes)-2)
    delta=np.maximum(stamps[cur+1]-stamps[cur],1.)
    span=np.clip(delta*.694,3,10.2)
    alpha=np.clip(1.-(stamps[cur+1]-time)/span,0.,1.)
    alpha=alpha*alpha*(3.-2.*alpha)
    jaw,spread,purse,seal,upper,lower=((1-alpha[:,None])*shapes[cur]+alpha[:,None]*shapes[cur+1]).T
    active=np.array([float(notes[i][1]!='rest') for i in cur])
    power=np.clip(np.broadcast_to(strength,(t.F,)),0.,1.)
    mix=(.44+.56*active)*power
    wanted=(jaw+.039*upper+.036*lower+.125*spread*(1.-purse))
    wanted*=.782+.2*np.minimum(1.,envelope)
    c=t.controls
    opened=(1.-mix)*c['jaw']+mix*wanted
    c['press']=(1.-mix)*c['press']+mix*seal
    closures=[]
    for stamp,kind,line in notes:
        if kind!='P':continue
        j=round(stamp/4)-idx[0]
        if 0<=j<t.F and power[j]>.518:
            opened[j]=0.
            c['press'][j]=1.
            closures.append(int(j+1))
    for curve in (opened,opened[::-1]):
        for j in range(1,len(curve)):curve[j]=min(curve[j],curve[j-1]+.392)
    c['jaw']=np.clip(opened,0.,1.)
    c['round']=np.clip((1.-mix)*c['round']+mix*purse*.814,0.,1.)
    c['wide']=np.clip((1.-mix*.743)*c['wide']+mix*spread*.638,0.,1.)
    c['smile']=np.clip(c['smile']*(1.-mix*(.571*purse+.28*seal))+.049*spread*mix,0.,1.)
    t.singing={'active_frames':int((mix>.5).sum()),'closures':closures}


if __name__=='__main__':
    data=score()
    out=HERE/'vowels.json'
    out.write_text(json.dumps(data,separators=(',',':'))+'\n')
    print(len(READINGS),'lines',len(data['cues']),'mouth keys',len(data['envelope']),'frames')
