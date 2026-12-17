import os, subprocess, glob, torch, torch.nn as nn, torch.nn.functional as F, numpy as np, tarfile, time
os.chdir("/content")
import sys
if not os.path.isdir("in"): tarfile.open("clips.tar").extractall("in")
BATCH=globals().get("BATCH")
class SRVGG(nn.Module):
    def __init__(s, nf=64, nc=16, up=4):
        super().__init__(); s.up=up
        b=[nn.Conv2d(3,nf,3,1,1), nn.PReLU(nf)]
        for _ in range(nc): b+=[nn.Conv2d(nf,nf,3,1,1), nn.PReLU(nf)]
        b+=[nn.Conv2d(nf,3*up*up,3,1,1)]
        s.body=nn.ModuleList(b); s.ups=nn.PixelShuffle(up)
    def forward(s,x):
        o=x
        for m in s.body: o=m(o)
        return s.ups(o)+F.interpolate(x,scale_factor=s.up,mode="nearest")
dev="cuda"; m=SRVGG(); sd=torch.load("animevideov3.pth",map_location="cpu"); m.load_state_dict(sd.get("params",sd)); m=m.half().to(dev).eval()
W,H=1280,720; OW,OH=1920,1080; ALPHA=0.6
os.makedirs("out",exist_ok=True)
for src in [f"in/{b}" for b in BATCH]:
    t=time.time(); name=os.path.basename(src)
    fps=subprocess.run(["ffprobe","-v","error","-select_streams","v","-show_entries","stream=r_frame_rate","-of","csv=p=0",src],capture_output=True,text=True).stdout.strip()
    dec=subprocess.Popen(["ffmpeg","-v","error","-i",src,"-vf",f"scale={W}:{H}","-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
    enc=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{OW}x{OH}","-r",fps,"-i","-","-c:v","libx264","-preset","slow","-crf","14","-pix_fmt","yuv420p","out/"+name],stdin=subprocess.PIPE)
    n=0
    while True:
        buf=dec.stdout.read(W*H*3)
        if len(buf)<W*H*3: break
        x=torch.frombuffer(bytearray(buf),dtype=torch.uint8).to(dev).view(H,W,3).permute(2,0,1)[None].half()/255
        with torch.no_grad():
            sr=m(x).clamp(0,1)
            sr=F.interpolate(sr.float(),size=(OH,OW),mode="bicubic",antialias=True)
            base=F.interpolate(x.float(),size=(OH,OW),mode="bicubic",antialias=False)
            y=(ALPHA*sr+(1-ALPHA)*base).clamp(0,1)
        enc.stdin.write((y[0].permute(1,2,0)*255+.5).byte().cpu().numpy().tobytes()); n+=1
    enc.stdin.close(); enc.wait(); dec.wait()
    print(name,n,"frames",round(time.time()-t,1),"s",flush=True)
print("BATCHDONE")
