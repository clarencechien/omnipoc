import sys
from transformers import pipeline
from PIL import Image
p=pipeline("depth-estimation",model="depth-anything/Depth-Anything-V2-Small-hf",device="cpu")
for src,dst in zip(sys.argv[1::2],sys.argv[2::2]):
    im=Image.open(src).convert("RGB").resize((1280,720))
    d=p(im)["depth"].resize((1280,720)); d.save(dst); print("ok",dst)
