# usage: gen_v2.py out.mp4 DUR RES "prompt" first.png [last.png]
import os, sys, time, base64
from google import genai
from google.genai import types
out, dur, res, prompt, *imgs = sys.argv[1:]
refs=[i[4:] for i in imgs if i.startswith("ref:")]; imgs=[i for i in imgs if not i.startswith("ref:")]
c = genai.Client(api_key=os.environ["gemini_key"], http_options=types.HttpOptions(timeout=900_000, api_version="v1beta"))
inp = [{"type": "image", "data": base64.b64encode(open(i, "rb").read()).decode(), "mime_type": "image/png"} for i in imgs+refs]
tail = " Single continuous shot, no scene cuts, no camera cuts. Keep the hand-painted Japanese slice-of-life anime film style and the exact faces of the image throughout. No on-screen text, no subtitles."
if refs: tail += " The FIRST image is the exact starting frame; the remaining images are character reference sheets only, used to keep every face identical, never shown on screen."
elif len(imgs)==2: tail += " Start exactly on the first image and end exactly on the second image."
else: tail += " Use this image as the starting frame."
inp.append({"type": "text", "text": prompt + tail})
for a in range(3):
    try:
        it = c.interactions.create(model="gemini-omni-1.2-flash", input=inp,
            response_format={"type": "video", "delivery": "uri", "aspect_ratio": "16:9", "duration": f"{dur}s", "resolution": res})
        v = it.output_video
        if v and v.uri:
            open(out, "wb").write(c.files.download(file=v.uri)); print("ok", out); sys.exit(0)
        if v and v.data:
            open(out, "wb").write(base64.b64decode(v.data)); print("ok", out); sys.exit(0)
        print("no video", a, str(it)[:300], file=sys.stderr)
    except Exception as e:
        print("err", a, str(e)[:400], file=sys.stderr); time.sleep(10)
sys.exit(1)
