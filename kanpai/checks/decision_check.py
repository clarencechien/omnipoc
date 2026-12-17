import os,base64,sys
from google import genai
c=genai.Client(api_key=os.environ["gemini_key"],http_options={"api_version":"v1beta"})
N=lambda s:{"type":"noul","instructions":s}
Q11={"raise_toward":N("At some point, do several seated people extend their arms holding glasses toward the middle of the table, as in a group toast?"),
 "glasses_meet":N("Do the glasses of different people touch or clink together?"),
 "glass_on_head":N("Does anyone hold a glass above or on top of their head?"),
 "drink_motion":N("Does anyone bring a glass to their mouth as if drinking?"),
 "arms_bent_back":N("Does any arm bend backwards or at an impossible angle?"),
 "clipping":N("Does any body part pass through a table, chair or another person?"),
 "toast_score":{"type":"score","instructions":"How clearly does this clip read as a group of people doing a kanpai / cheers toast?","criteria":["not at all","barely","somewhat","clearly","unmistakably"]}}
Q19={"typing":N("Are the seated people with laptops typing, with both hands on the keyboard?"),
 "hands_in_air":N("Does any typing person hold their hands in the air, clearly away from the keyboard?"),
 "crossed":N("Are any typing person's wrists or forearms crossed over each other?"),
 "palms_up":N("Does any typing person have their palms facing up instead of down toward the keyboard?"),
 "talking":N("Are some people turned toward each other as if talking?"),
 "arms_bent_back":N("Does any arm bend backwards or at an impossible angle?"),
 "clipping":N("Does any body part pass through a desk, laptop, chair or another person?"),
 "office_score":{"type":"score","instructions":"How clearly does this clip read as coworkers working late in an office, some typing and some chatting?","criteria":["not at all","barely","somewhat","clearly","unmistakably"]}}
for p,qs in (("/tmp/old19.mp4",Q19),("grey_19_ik.mp4",Q19)):
    b=base64.b64encode(open(p,"rb").read()).decode()
    r=c.decisions.create(model="gemini-decision-2",input=[{"type":"text","text":"A 3D greybox animation of mannequins used to plan a music video shot."},{"type":"video","data":b,"mime_type":"video/mp4","resolution":"low"}],questions=qs)
    print(p,{k:round(a.noul if a.type=="noul" else a.score,2) for k,a in r.answers.items()},flush=True)
