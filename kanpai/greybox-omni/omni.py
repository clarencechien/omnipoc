import os, sys, time, base64
from concurrent.futures import ThreadPoolExecutor
from google import genai
from google.genai import types
c=genai.Client(api_key=os.environ["gemini_key"],http_options=types.HttpOptions(timeout=900_000,api_version="v1beta"))
A="/home/user/mv/v2/anchor/"
img=lambda p:{"type":"image","data":base64.b64encode(open(p,"rb").read()).decode(),"mime_type":"image/png"}
ACT={"11":"Everyone raises their beer mugs toward the middle of the table and clinks them together, laughing, then takes a sip; the owner works behind the counter.",
"19":"Three of them type on their laptops with both hands; the bob-haired woman and the ponytail woman chat with each other; calm working mood."}
def run(job):
    k,mode=job
    if mode=="A":
        v=c.files.upload(file=os.environ.get("GREY",f"grey_{k}_ik.mp4"),config={"mime_type":"video/mp4"})
        while v.state and v.state.name=="PROCESSING": time.sleep(3); v=c.files.get(name=v.name)
        inp=[{"type":"video","uri":v.uri},img(f"p{k}.png"),img(A+"face.png"),img(A+"crew.png"),
             {"type":"text","text":"Re-render this 3D greybox video as a finished Japanese slice-of-life anime film shot, keeping EXACTLY the same camera movement (slow dolly-in), room layout, every person's position and the timing of their movements. The first image is the finished look of the first frame: match its art style, room, characters and faces; the other images are character sheets. "+ACT[k]+" Natural hands and fingers. Single continuous shot, no cuts, hand-painted gouache style, no greybox shapes, no text."}]
    else:
        inp=[img(f"p{k}.png"),img(A+"face.png"),img(A+"crew.png"),
             {"type":"text","text":"The first image is the start frame; the other images are character sheets for faces and outfits. Slow gentle dolly-in, camera otherwise steady. "+ACT[k]+" Keep every person in their seat. Natural hands and fingers. Single continuous shot, no scene cuts, Japanese slice-of-life anime film, hand-painted gouache style, no text."}]
    for t in range(2):
        try:
            it=c.interactions.create(model="gemini-omni-1.2-flash",input=inp,response_format={"type":"video","delivery":"uri","aspect_ratio":"16:9","duration":"5s","resolution":"360p"})
            o=it.output_video; out=os.environ.get("OUT",f"o{k}{mode}.mp4")
            open(out,"wb").write(c.files.download(file=o.uri) if o.uri else base64.b64decode(o.data)); return out,"ok"
        except Exception as e: err=str(e)[:300]
    return f"o{k}{mode}","err "+err
with ThreadPoolExecutor(4) as ex:
    for r in ex.map(run,[tuple(os.environ.get("JOB","11A")[:2:1].split()) and (os.environ.get("JOB","11A")[:2],os.environ.get("JOB","11A")[2])]): print(*r,flush=True)
