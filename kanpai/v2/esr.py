import sys, torch, torch.nn as nn, torch.nn.functional as F, numpy as np
from PIL import Image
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
m=SRVGG(); sd=torch.load("animevideov3.pth",map_location="cpu"); m.load_state_dict(sd.get("params",sd)); m.eval()
torch.set_num_threads(4)
for src,dst in zip(sys.argv[1::2],sys.argv[2::2]):
    a=np.asarray(Image.open(src).convert("RGB"),dtype=np.float32)/255
    with torch.no_grad(): y=m(torch.from_numpy(a).permute(2,0,1)[None]).clamp(0,1)[0].permute(1,2,0).numpy()
    Image.fromarray((y*255+.5).astype(np.uint8)).resize((1920,1080),Image.LANCZOS).save(dst)
