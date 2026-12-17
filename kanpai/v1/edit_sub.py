import numpy as np, subprocess
bt=np.load("beats.npy"); END=197.6; N=23
bars=bt[::4]  # candidate downbeat-ish cuts
cuts=[0.0]
for k in range(1,N):
    target=END*k/N
    c=bars[np.argmin(abs(bars-target))]
    cuts.append(float(c))
cuts.append(END)
durs=np.diff(cuts); print(np.round(cuts,2)); print(np.round(durs,2), durs.max())
assert durs.max()<=10.0 and durs.min()>4
inputs=[]; fc=[]
for i,d in enumerate(durs):
    inputs+=["-i",f"vid/{i+1:02d}.mp4"]
    fc.append(f"[{i}:v]trim=0:{d:.4f},setpts=PTS-STARTPTS,scale=1280:720,fps=24,format=yuv420p[v{i}]")
fc.append("".join(f"[v{i}]" for i in range(N))+f"concat=n={N}:v=1:a=0[cat]")
inputs+=["-loop","1","-i","img/title.png","-loop","1","-i","img/blank.png","-i","audio/song.mp3"]
t,e,a=N,N+1,N+2
fc.append(f"[{t}:v]format=rgba,fade=in:st=1.2:d=1:alpha=1,fade=out:st=6.5:d=1:alpha=1,trim=0:8[tt]")
fc.append(f"[{e}:v]format=rgba,trim=0:{END},setpts=PTS-STARTPTS,fade=in:st={END-5}:d=1.2:alpha=1[ee]")
fc.append("[cat][tt]overlay=eof_action=pass[c1];[c1][ee]overlay=shortest=1,fade=in:st=0:d=1,fade=out:st=%.2f:d=1.5,subtitles=lyrics.ass[vout]"%(END-1.5))
cmd=["ffmpeg","-y","-v","error"]+inputs+["-filter_complex",";".join(fc),"-map","[vout]","-map",f"{a}:a:0","-c:v","libx264","-preset","medium","-crf","19","-c:a","aac","-b:a","192k","-t",str(END),"-movflags","+faststart","out/kanpai_quest_mv_sub.mp4"]
subprocess.run(["mkdir","-p","out"]); subprocess.run(cmd,check=True)
open("cuts.txt","w").write("\n".join(f"{i+1:02d} {cuts[i]:.2f}" for i in range(N)))
