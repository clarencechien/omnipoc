import os, sys, base64, argparse, json
from google import genai
from google.genai import types
p=argparse.ArgumentParser(); p.add_argument("prompt"); p.add_argument("out"); p.add_argument("--ref",action="append",default=[])
p.add_argument("--size",default="2K"); p.add_argument("--aspect",default="16:9"); p.add_argument("--think",default=None)
a=p.parse_args()
c=genai.Client(api_key=os.environ["gemini_key"],http_options=types.HttpOptions(api_version="v1beta",timeout=600_000))
inp=[{"type":"image","data":base64.b64encode(open(r,"rb").read()).decode(),"mime_type":"image/png" if r.endswith("png") else "image/jpeg"} for r in a.ref]
inp.append({"type":"text","text":a.prompt})
kw=dict(model="gemini-nano-banana-3",input=inp,response_format={"type":"image","aspect_ratio":a.aspect,"image_size":a.size,"mime_type":"image/png"})
if a.think: kw["generation_config"]={"thinking_level":a.think}
for i in range(3):
    try:
        it=c.interactions.create(**kw); img=it.output_image
        if img and img.data:
            open(a.out,"wb").write(base64.b64decode(img.data)); u=getattr(it,"usage",None)
            print("ok",a.out, (u.model_dump() if u else "")); sys.exit(0)
        print("noimg",str(it)[:300],file=sys.stderr)
    except Exception as e: print("err",i,str(e)[:300],file=sys.stderr)
sys.exit(1)
