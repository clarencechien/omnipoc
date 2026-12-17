# gacha gate v3: faces per person vs sheets, main character presence, framing. usage: gate3.py <shot> <video> [res]
import os,sys,base64
from google import genai
c=genai.Client(api_key=os.environ["gemini_key"],http_options={"api_version":"v1beta"})
A="/home/user/mv/v2/anchor/"
N=lambda s:{"type":"noul","instructions":s}
MAN="the main man (navy suit, red tie, glasses, black hair with grey streaks, as in image 1)"
PEOPLE={"11":["the young man in the white shirt","the grey-haired senior in the grey vest","the bob-haired woman in the beige cardigan","the ponytail woman in the mustard sweater"],
        "19":["the young man in the white shirt","the grey-haired senior in the grey vest","the bob-haired woman","the ponytail woman in the mustard sweater"]}
def qs(k):
    q={"man_face_drift":N(f"At any moment, does the face or hair of {MAN} look different from image 1 (different hairstyle or hair colour, different face shape, missing glasses)?"),
       "man_face_distort":N(f"At any moment, is the face of {MAN} distorted, smeared, melted or asymmetrical?"),
       "man_cut_off":N(f"At any moment, is {MAN} cut off by the frame edge so that his face is not fully visible, or does he leave the frame?"),
       "man_visible_all":N(f"Is {MAN}'s whole face visible in every second of the clip?"),
       "any_face_distort":N("At any moment, is anyone's face distorted, smeared, melted or does it change identity?")}
    for i,p in enumerate(PEOPLE[k]):
        q[f"p{i}_distort"]=N(f"At any moment, is the face of {p} distorted, smeared or changing identity?")
        q[f"p{i}_cut_off"]=N(f"At any moment, is {p} cut off by the frame edge or out of frame?")
    return q
k,vid=sys.argv[1],sys.argv[2]; res=sys.argv[3] if len(sys.argv)>3 else "high"
im=lambda p:{"type":"image","data":base64.b64encode(open(p,"rb").read()).decode(),"mime_type":"image/png","resolution":"medium"}
inp=[{"type":"text","text":"Image 1 is the main man's face sheet, image 2 the coworkers' sheet. The video is an AI-generated anime music video shot of these people; check it strictly, frame by frame."},
     im(A+"face.png"),im(A+"crew.png"),{"type":"video","data":base64.b64encode(open(vid,"rb").read()).decode(),"mime_type":"video/mp4","resolution":res}]
r=c.decisions.create(model="gemini-decision-2",input=inp,questions=qs(k))
print(os.path.basename(vid),res,{kk:round(a.noul,2) for kk,a in r.answers.items()},"tok",getattr(r,"usage",None) and getattr(r.usage,"total_input_tokens",None) or "",flush=True)
