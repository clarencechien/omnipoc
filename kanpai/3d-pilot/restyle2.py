import subprocess, sys
from concurrent.futures import ThreadPoolExecutor
A="../v2/anchor/"; ST="../v2/style/A.png"
ACT={"office17":"daytime office: the man (navy suit, grey-streaked hair, glasses) takes off his name badge and joins the young brown-haired coworker in a white shirt and the ponytail woman in a mustard sweater at the whiteboard.",
"office19":"daytime office: the man, the young brown-haired man, the bob-haired woman in beige cardigan, the grey-haired senior in grey vest and the ponytail woman in mustard sweater work together around the long wooden table with laptops and papers; the floating white paper-lantern companion with cyan eyes hovers above the table.",
"office20a":"daytime office: the whiteboard on the back wall is covered in a mass of red sticky notes like a looming monster; the man and two coworkers (young man in white shirt, ponytail woman in mustard sweater) stand before it rolling up their sleeves.",
"izakaya11":"night izakaya: the man sits at the centre of the far side, the young man on his right, the senior in grey vest on his left, the bob woman and the ponytail woman on the near side seen from behind, the owner in navy samue and white headband behind the counter at back left; everyone raises beer mugs and clinks them together, red paper lantern glowing."}
MASTER={"office17":A+"office_day2.png","office19":A+"office_day2.png","office20a":A+"office_day2.png","izakaya11":A+"master.png"}
def run(job):
    k,usedepth=job
    refs=[f"grey2_{k}.png"]+([f"depthn_{k}.png"] if usedepth else [])+[MASTER[k],ST,A+"face.png",A+"crew.png"]+([A+"lantern.png"] if k=="office19" else [])
    p=("Image 1 is a 3D greybox layout render with outlined props (office chairs, desks with monitors, windows with frames, paper-lantern lamp, stools, mugs, hanging red lantern). Every prop in image 1 must appear as that same object type in the same place; do not add or remove furniture. Repaint it as a finished frame while keeping its camera angle, lens, room layout, furniture positions and every person's position and pose EXACTLY as in image 1. "
       +("Image 2 is its depth map (white = near), use it to keep the exact spatial depth. " if usedepth else "")
       +"Use the scene master reference for the real look of the room (materials, colours, windows, props), the character sheets for faces and outfits, and the style reference for the art style. Scene: "+ACT[k]
       +" STYLE: Japanese slice-of-life theatrical anime film, hand-painted gouache, soft cel shading, muted palette, film grain. No text, no watermark, no greybox look.")
    out=f"paint2_{k}{'_d' if usedepth else ''}.png"
    cmd=["python3","../scripts/nb3.py",p,out]
    for r in refs: cmd+=["--ref",r]
    r=subprocess.run(cmd,capture_output=True,text=True); return out,r.stdout[:20]+r.stderr[-200:]
jobs=[(k,False) for k in ACT]
with ThreadPoolExecutor(5) as ex:
    for o in ex.map(run,jobs): print(*o)
