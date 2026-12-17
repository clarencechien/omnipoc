import subprocess
from concurrent.futures import ThreadPoolExecutor
ST=" STYLE: exactly the style reference: Japanese slice-of-life theatrical anime film, hand-painted gouache, soft cel shading, clean thin linework, low saturation. Characters match their sheets exactly. Single 16:9 film frame, no text or letters."
OFF=" Use the office establishing reference for the room (the man's desk by the large window on the right), daytime version with soft daylight."
SEP=" Fully desaturated faded sepia monochrome flashback like an old photo; a noticeably YOUNGER version of the man (late twenties, fully black hair, no stubble, same rectangular glasses, cheaper dark suit)."
F="v2/anchor/face.png";S="v2/style/A.png";C="v2/anchor/crew.png";O="v2/anchor/office.png";L="v2/anchor/lantern.png"
J={
"15":("Bright clean Japanese clinic consultation room in the daytime: the man in his shirt sits on a stool and a doctor hands him a paper health-checkup result sheet with red highlighted boxes; he stares at it in comic shock, a sweat drop on his temple.",[S,F]),
"16":("Morning commuter train interior, soft sunrise light: the man stands holding a strap by the window, pushes his glasses up with one finger and gazes far out at the sunrise over the city with a sharp curious look.",[S,F]),
"17":("Daytime office meeting corner by the window: the man unclips his company ID badge and tucks it into his pocket, rolls up his sleeves and sits down at a whiteboard together with the young male coworker and the ponytail woman, relaxed and engaged."+OFF,[O,S,F,C]),
"18":("Daytime office: in the foreground the energetic young male coworker dashes past carrying a stack of files with motion lines, while behind him the man calmly pours hand-drip coffee from a kettle into a cup at his desk by the window, smiling knowingly."+OFF,[O,S,F,C]),
"19":("Daytime office: the man, the four coworkers and the small white paper-lantern AI companion all sit around one big shared desk with laptops and coffee cups, working together and laughing, the AI companion pointing at a screen."+OFF,[O,S,F,C,L]),
"20a":("Evening office: the man, the four coworkers and the lantern AI companion stand facing a huge whiteboard completely covered in red sticky notes like a towering final boss, rolling up sleeves with determined faces."+OFF,[O,S,F,C,L]),
"22":("Late at night at an old train station platform: the young man sprints desperately with his briefcase as the doors of the last train close in front of him, his hand reaching out."+SEP,[S,F]),
"23":("Late at night, the young man walks alone along a riverside embankment, stops and looks at the city night view across the river, and a small smile appears on his tired face."+SEP,[S,F]),
"28":("Group commemorative shot inside the izakaya at the group table as in the master layout: the man in the centre with the four coworkers and the owner squeezed around him, all raising mugs toward the camera like a group photo, warm amber light, a few paper streamers.",["v2/anchor/master.png",S,F,C]),
}
def run(k):
    pr,refs=J[k];a=["python3","scripts/nb3.py",pr+ST,f"v2/shots/{k}.png"]
    for r in refs:a+=["--ref",r]
    r=subprocess.run(a,capture_output=True,text=True);print(k,r.stdout[:15],r.stderr[-150:],flush=True)
with ThreadPoolExecutor(9) as ex: list(ex.map(run,J))
