import sys, cv2, numpy as np, subprocess
src,dep,out,dur=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4])
im=cv2.imread(src); H,W=im.shape[:2]
d=cv2.imread(dep,cv2.IMREAD_GRAYSCALE).astype(np.float32); d=cv2.resize(d,(W,H),interpolation=cv2.INTER_CUBIC)
d=cv2.GaussianBlur(d,(0,0),W/300); d=(d-d.min())/(d.max()-d.min()+1e-6)  # 1 = near
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); cx,cy=W/2,H/2
n=int(dur*25); OW,OH=1280,720
p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{OW}x{OH}","-r","25","-i","-","-c:v","libx264","-crf","16","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
for i in range(n):
    t=i/(n-1); e=t*t*(3-2*t)            # smoothstep easing
    z=1.04+0.04*e                        # gentle push-in, margin hides edges
    sx=(e-0.5)*0.018*W                   # lateral camera move
    shift=sx*(0.25+d)                    # near moves more
    mx=(xx-cx)/z+cx - shift; my=(yy-cy)/(z+0.015*e*d)+cy
    f=cv2.remap(im,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
    p.stdin.write(cv2.resize(f,(OW,OH),interpolation=cv2.INTER_AREA).tobytes())
p.stdin.close(); p.wait(); print("ok",out)
