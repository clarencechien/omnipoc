import os, sys, time, base64
from google import genai
from google.genai import types
c=genai.Client(api_key=os.environ["gemini_key"],http_options=types.HttpOptions(timeout=900_000,api_version="v1beta"))
v=c.files.upload(file="grey_izakaya11_dolly.mp4",config={"mime_type":"video/mp4"})
while v.state and v.state.name=="PROCESSING": time.sleep(3); v=c.files.get(name=v.name)
img=lambda p:{"type":"image","data":base64.b64encode(open(p,"rb").read()).decode(),"mime_type":"image/png"}
inp=[{"type":"video","uri":v.uri},img("paint_izakaya11_d.png"),img("../v2/anchor/face.png"),
 {"type":"text","text":"Re-render this 3D greybox video as a finished Japanese slice-of-life anime film shot, keeping EXACTLY the same camera movement (slow dolly-in), room layout and every person's position. The image is the finished look of the first frame: match its art style, room, characters and faces; the second image is the main man's face sheet. During the shot everyone raises their beer mugs and clinks them together, laughing; the owner works behind the counter. Single continuous shot, no cuts, hand-painted gouache style, no greybox shapes, no text."}]
try:
    it=c.interactions.create(model="gemini-omni-1.2-flash",input=inp,response_format={"type":"video","delivery":"uri","aspect_ratio":"16:9","duration":"5s","resolution":"720p"})
    o=it.output_video
    open("omni_izakaya11_from_grey.mp4","wb").write(c.files.download(file=o.uri) if o.uri else base64.b64decode(o.data)); print("ok")
except Exception as e: print("err",str(e)[:600])
