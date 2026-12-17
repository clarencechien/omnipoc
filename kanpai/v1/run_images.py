import json, subprocess, os, sys
from concurrent.futures import ThreadPoolExecutor
STYLE="Japanese anime feature-film style, hand-painted backgrounds, warm paper-lantern glow mixed with neon, subtle ukiyo-e woodblock textures and washi paper grain, cinematic composition, 16:9 film frame. Keep the man (early forties, black hair greying at temples, light stubble, rectangular glasses, navy suit, red tie) and the white paper-lantern AI spirit consistent with the reference character sheet. No text, no captions, no signage letters."
shots=json.load(open("shots.json")); only=sys.argv[1:]
def run(s):
    out=f"img/{s[0]}.png"
    if (only and s[0] not in only) or (not only and os.path.exists(out)): return
    r=subprocess.run(["python3","scripts/gen_image.py",s[1]+" "+STYLE,out,"--ref","img/charsheet.png"],capture_output=True,text=True)
    print(s[0], r.stdout.strip(), r.stderr.strip()[-200:], flush=True)
with ThreadPoolExecutor(5) as ex: list(ex.map(run,shots))
