import json, subprocess, os, sys
from concurrent.futures import ThreadPoolExecutor
shots=json.load(open("shots.json"))
def run(s):
    out=f"vid/{s[0]}.mp4"
    if os.path.exists(out): return
    r=subprocess.run(["python3","scripts/gen_video.py",f"img/{s[0]}.png",s[2],out],capture_output=True,text=True)
    print(s[0], r.stdout.strip(), r.stderr.strip()[-300:], flush=True)
with ThreadPoolExecutor(4) as ex: list(ex.map(run,shots))
