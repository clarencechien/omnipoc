import os,base64
from google import genai
c=genai.Client(api_key=os.environ["gemini_key"],http_options={"api_version":"v1beta"})
N=lambda s:{"type":"noul","instructions":s}
COMMON={"face_change":N("Does any person's face or identity visibly change during the clip?"),
 "bad_hands":N("Are there any deformed hands, extra or missing fingers, or fused hands?"),
 "morph":N("Do any objects (mugs, laptops, chairs, plates) appear, disappear or morph during the clip?"),
 "cut":N("Is there a scene cut or sudden jump in the clip?"),
 "seat_swap":N("Does any person change seat or teleport?"),
 "framing_lost":N("Does the camera move so much that a main person ends up cut off at the frame edge?"),
 "follows":N("Video 2 is a 3D mannequin plan of the same shot. Does video 1 follow the same camera movement and the same timing of people's movements as video 2?")}
Q={"11":{"clink":N("Do several people's beer mugs touch together in a toast?"),"toast_score":{"type":"score","instructions":"How clearly does this clip read as a group kanpai toast?","criteria":["not at all","barely","somewhat","clearly","unmistakably"]}},
 "19":{"typing":N("Are the people with laptops typing with both hands on the keyboard?"),"talking":N("Are two of the women talking to each other?")}}
v=lambda p:{"type":"video","data":base64.b64encode(open(p,"rb").read()).decode(),"mime_type":"video/mp4","resolution":"low"}
for k in ("11","19"):
    for m in "AB":
        r=c.decisions.create(model="gemini-decision-2",input=[{"type":"text","text":"Video 1 is an AI-generated anime music video shot. Video 2 is its 3D greybox plan."},v(f"o{k}{m}.mp4"),v(f"grey_{k}_ik.mp4")],questions={**COMMON,**Q[k]})
        print(k+m,{kk:round(a.noul if a.type=="noul" else a.score,2) for kk,a in r.answers.items()},flush=True)
