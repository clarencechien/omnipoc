import os, json, glob
from google import genai
from google.genai import types
from concurrent.futures import ThreadPoolExecutor
c=genai.Client(api_key=os.environ["gemini_key"])
cfg=types.GenerateContentConfig(response_mime_type="application/json",thinking_config=types.ThinkingConfig(thinking_level="minimal"),temperature=0)
P="""Transcribe the sung/rapped vocals in this 20-second audio clip (Japanese with some English). Split into short phrases as sung.
For each phrase give start and end time in seconds relative to the start of this clip. If there are no vocals, return [].
Return JSON only: list of {"start": s, "end": s, "text": "..."}"""
def run(s):
    a=types.Part.from_bytes(data=open(f"chunks/c{s}.mp3","rb").read(),mime_type="audio/mpeg")
    for _ in range(3):
        try:
            r=c.models.generate_content(model="gemini-3.5-flash-lite",contents=[a,P],config=cfg); return s,json.loads(r.text)
        except Exception as e: err=e
    return s,[]
starts=sorted(int(p[8:-4]) for p in glob.glob("chunks/c*.mp3"))
with ThreadPoolExecutor(8) as ex: res=list(ex.map(run,starts))
json.dump(res,open("transcript_chunks.json","w"),ensure_ascii=False)
for s,l in res:
    for x in l: print(f"{s+x['start']:6.1f}-{s+x['end']:6.1f} {x['text']}")
