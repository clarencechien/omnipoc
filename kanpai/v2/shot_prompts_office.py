import subprocess
from concurrent.futures import ThreadPoolExecutor
A="v2/anchor/"
ROOM=" ROOM: this is the exact same office as the office master and top-down plan references: uniform blue-grey carpet floor everywhere (no wood, no tiles); big window wall on the right; the man's desk by the right window with a small round white paper-lantern desk lamp as the ONLY lamp in the room (no angle-poise lamps); small coffee shelf against the right wall in front of his desk; ONE simple long rectangular wooden table in the centre running front-to-back with three chairs per side; four coworker desks along the left wall; whiteboard on the back wall with the door to its left; water cooler back-right. Keep layout, furniture, floor and wall colours identical to the references."
ST=" STYLE: exactly the style reference: Japanese slice-of-life theatrical anime film, hand-painted gouache, soft cel shading, muted palette, film grain. The man must match the face sheet (same face, glasses, grey-streaked hair, navy suit). Single frame, no text, no captions, no watermark."
S=[A+"../style/A.png"]; F=A+"face.png"; C=A+"crew.png"; L=A+"lantern.png"; N=A+"office_night2.png"; D=A+"office_day2.png"; P=A+"office_plan2.png"
jobs={
"04":("NIGHT. Camera at the centre worktable looking toward the right window wall. The man stands at his desk by the window switching off his monitor, looking out at blurred city neon, rolling his shoulders; other desks empty and dark. Cool indigo night light with only the warm glow of his paper-lantern lamp.",[S[0],N,P,F]),
"06a":("Desaturated faded sepia flashback, NIGHT, same office twenty years ago. Camera near the door looking diagonally to the right window. A much younger version of the man (late twenties, black hair, same glasses) stands next to his desk by the window struggling to carry a tall wobbling stack of documents, tired face.",[S[0],N,P,F]),
"06b":("Same camera position and framing as a diagonal view from near the door toward the right window, full colour, present-day MORNING. The man in his forties stands confidently beside his desk by the window, a light smile, looking up and forward, desk tidy, soft morning daylight.",[S[0],D,P,F]),
"07":("Late afternoon warm light. Medium two-shot at the man's desk by the right window: the man, seated, hands a small task card to the floating white paper-lantern AI companion from the lantern sheet, which salutes with its tiny arm, cyan eyes glowing. Window and coffee counter visible behind.",[S[0],D,P,F,L]),
"17":("DAYTIME. Camera from the centre of the room looking at the back wall. The man takes off his name badge and slips it into his pocket, sleeves rolled up, joining the young messy-brown-haired coworker and the ponytail woman from the crew sheet at the whiteboard on the back wall; the long table in the foreground.",[S[0],D,P,F,C]),
"18":("DAYTIME. Camera from the left side of the room looking toward the right window. In the foreground the young messy-brown-haired coworker from the crew sheet rushes past hugging a stack of files (motion blur); in the background the man calmly hand-drips coffee at the coffee counter beside his desk by the window, morning sun.",[S[0],D,P,F,C]),
"19":("DAYTIME. Camera at the front looking over the long wooden table in the centre, whiteboard on the back wall behind. The man, the four coworkers from the crew sheet and the floating paper-lantern companion work together around the table, laptops and papers, relaxed and friendly.",[S[0],D,P,F,C,L]),
"20a":("DAYTIME but tense. Camera from the worktable looking at the back wall: the whiteboard is completely covered in a mass of red sticky notes like a looming monster, faintly glowing; the man and two coworkers from the crew sheet stand before it, rolling up their sleeves, determined.",[S[0],D,P,F,C]),
"20b":("Same camera and framing as looking at the back-wall whiteboard from the worktable, warm golden late afternoon: the whiteboard is now cleared, only a few green notes; the man and ONLY the four office coworkers from the crew sheet (young man, bob woman, grey-haired senior, ponytail woman; NOT the izakaya owner with the headband) high-five joyfully, the paper-lantern companion bobbing happily.",[S[0],D,P,F,C,L]),
}
def run(k):
    t,refs=jobs[k]; cmd=["python3","scripts/nb3.py",t+ROOM+ST,f"v2/shots/{k}.png"]
    for r in refs: cmd+=["--ref",r]
    r=subprocess.run(cmd,capture_output=True,text=True); return k,r.stdout[-200:]+r.stderr[-300:]
with ThreadPoolExecutor(5) as ex:
    for k,o in ex.map(run,jobs): print(k,o.split("{")[0].strip())
