import subprocess
from concurrent.futures import ThreadPoolExecutor
A="/home/user/mv/v2/anchor/"; ST="/home/user/mv/v2/style/A.png"
ACT={"11":("night izakaya: five coworkers around one wooden table: the man (navy suit, grey-streaked hair, glasses) and two others on the far side, two on the near side seen from behind; the owner in navy samue and white headband behind the counter at back left; beer mugs in hand, red paper lantern glowing.",A+"master.png"),
"19":("daytime office: five coworkers at one long wooden table with laptops; three are typing on their laptops (including the man in navy suit with grey-streaked hair and glasses, nearest the camera on the right), two chat with each other.",A+"office_day2.png")}
def run(k):
    act,m=ACT[k]
    p=("Image 1 is a 3D greybox layout render of mannequins. Repaint it as a finished frame keeping its camera angle, lens, room layout, furniture positions and every person's position and pose EXACTLY as in image 1; every prop in image 1 stays the same object type in the same place, do not add or remove furniture or people. Mannequins become the real characters from the character sheets (faces, hair, outfits); give them natural relaxed hands. Use the scene master for the real look of the room and the style reference for the art style. Scene: "+act+
       " STYLE: Japanese slice-of-life theatrical anime film, hand-painted gouache, soft cel shading, muted palette, film grain. No text, no watermark, no greybox look.")
    cmd=["python3","/home/user/mv/scripts/nb3.py",p,f"p{k}.png","--ref",f"g{k}.png","--ref",m,"--ref",ST,"--ref",A+"face.png","--ref",A+"crew.png"]
    r=subprocess.run(cmd,capture_output=True,text=True); return k,r.stdout[:30]+r.stderr[-200:]
with ThreadPoolExecutor(2) as ex:
    for o in ex.map(run,["11","19"]): print(*o)
