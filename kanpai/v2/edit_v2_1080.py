import subprocess, os
V="v2/video/v1080/"; S="v2/shots/"; T="/tmp/seg1080"; os.makedirs(T,exist_ok=True)
N="scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,fps=25,setsar=1,format=yuv420p"
def clip(src,a,dur):
    return ["-ss",str(a),"-t",str(dur),"-i",src],f"{N},tpad=stop_mode=clone:stop_duration={dur}"
def still(img,dur):
    fr=int(dur*25)
    return ["-loop","1","-framerate","25","-t",str(dur),"-i",img],"scale=1920:1080:flags=lanczos,setsar=1,format=yuv420p"
E=[("01",[("s",S+"01.png",9.5)]),
 ("02",[("c",V+"02.mp4",0,6.0)]),
 ("03",[("c",V+"03.mp4",0,4.4)]),
 *[(k,[("c",V+k+".mp4",0,round(e-s,2))]) for k,s,e in [("04",19.9,24.6),("05",24.6,29.3),("06",29.3,34.0),("07",34.0,38.8),("08",38.8,43.4),("09",43.4,48.0),("11",56.5,61.6),("12",61.6,66.6),("13",66.6,76.0)]],
 ("14",[("s",S+"14.png",4.3)]),
 *[(k,[("c",V+k+".mp4",0,round(e-s,2))]) for k,s,e in [("15",80.3,85.1),("16",85.1,89.6),("17",89.6,94.3),("18",94.3,98.8),("19",98.8,103.5),("20",103.5,108.3),("21",108.3,117.5),("22",117.5,122.0),("23",122.0,126.6),("24",126.6,131.4),("25",131.4,136.2),("XX",0,0)] if k!="XX"],
 ("26",[("c",V+"26w.mp4",0,8.3)]),
 ("10",[("c",V+"10c.mp4",0,8.5)]),
 ("27",[("c",V+"10c.mp4",0,12)]),
 ("28",[("c",V+"11.mp4",0,5.1),("c",V+"12.mp4",0,4.7),("c",V+"13.mp4",0,4.2),("c",V+"28.mp4",0,6.5)]),
 ("29",[("c",V+"29.mp4",0,6),("s",S+"29b.png",2.4)]),
 ("30",[("s",S+"30a_exit.jpg",3),("c",V+"30.mp4",0,6),("s",S+"14.png",3.2)]),
]
E.sort(key=lambda e:int(e[0]))
segs=[]
for k,parts in E:
    for j,p in enumerate(parts):
        o=f"{T}/{k}_{j}.mp4"
        if p[0]=="s": inp,vf=still(p[1],p[2]); d=p[2]
        elif p[0]=="w":
            d=p[4]; f=d/p[3]; inp=["-ss",str(p[2]),"-t",str(p[3]),"-i",p[1]]
            vf=f"setpts={f}*PTS,minterpolate=fps=25:mi_mode=blend,{N},tpad=stop_mode=clone:stop_duration={d}"
        else: inp,vf=clip(p[1],p[2],p[3]); d=p[3]
        subprocess.run(["ffmpeg","-v","error","-y",*inp,"-vf",vf,"-t",str(d),"-an","-c:v","libx264","-preset","veryfast","-crf","16",o],check=True)
        segs.append(o)
open(f"{T}/list.txt","w").write("".join(f"file '{s}'\n" for s in segs))
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",f"{T}/list.txt","-i","audio/song.mp3",
  "-vf","fade=t=in:st=0:d=1,fade=t=out:st=195.6:d=2,subtitles=v2/lyrics_v2.ass","-map","0:v","-map","1:a",
  "-c:v","libx264","-preset","medium","-crf","19","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-shortest","-movflags","+faststart","v2/kanpai_quest_mv_v2_1080p.mp4"],check=True)
print("done")
