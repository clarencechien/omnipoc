# face check on stills: 5 frames, each upscaled 2x, compared with the face sheet
import os,sys,base64,subprocess,io
from PIL import Image
from google import genai
c=genai.Client(api_key=os.environ["gemini_key"],http_options={"api_version":"v1beta"})
A="/home/user/mv/v2/anchor/"
N=lambda s:{"type":"noul","instructions":s}
vid=sys.argv[1]; fr=[]
for t in (0.3,1.3,2.5,3.7,4.8):
    png=subprocess.run(["ffmpeg","-v","error","-ss",str(t),"-i",vid,"-frames:v","1","-vf","scale=iw*2:-1:flags=lanczos","-f","image2pipe","-vcodec","png","-"],capture_output=True).stdout
    fr.append({"type":"image","data":base64.b64encode(png).decode(),"mime_type":"image/png","resolution":"high"})
ref=lambda p:{"type":"image","data":base64.b64encode(open(p,"rb").read()).decode(),"mime_type":"image/png","resolution":"medium"}
q={}
for i in range(5):
    q[f"f{i}_man_same"]=N(f"In frame {i+1}, does the main man (navy suit, red tie, glasses) look like the same person as in the face sheet: same hairstyle and grey-streaked hair, same face shape, glasses?")
    q[f"f{i}_any_distort"]=N(f"In frame {i+1}, is anyone's face distorted, smeared, melted or badly drawn?")
inp=[{"type":"text","text":"The first image is the main man's face sheet. The next five images are frames 1-5 of one AI-generated anime shot. Judge faces strictly."},ref(A+"face.png")]+fr
r=c.decisions.create(model="gemini-decision-2",input=inp,questions=q)
a={k:round(v.noul,2) for k,v in r.answers.items()}
print(os.path.basename(vid)," same:",[a[f"f{i}_man_same"] for i in range(5)]," distort:",[a[f"f{i}_any_distort"] for i in range(5)])
