import os, sys, time
from google import genai
from google.genai import types
img, prompt, out = sys.argv[1], sys.argv[2], sys.argv[3]
dur = sys.argv[4] if len(sys.argv) > 4 else "10s"
client = genai.Client(api_key=os.environ["gemini_key"], http_options=types.HttpOptions(timeout=900_000, api_version="v1beta"))
f = client.files.upload(file=img, config={"mime_type": "image/png"})
while f.state and f.state.name == "PROCESSING":
    time.sleep(2); f = client.files.get(name=f.name)
inp = [{"type": "image", "uri": f.uri, "mime_type": "image/png"},
       {"type": "text", "text": prompt + " Keep the hand-painted Japanese anime film style of the image throughout. No on-screen text. Use this image as the starting frame."}]
for attempt in range(3):
    try:
        it = client.interactions.create(model="gemini-omni-1.2-flash", input=inp,
            response_format={"type": "video", "delivery": "uri", "aspect_ratio": "16:9", "duration": dur, "resolution": "720p"})
        v = it.output_video
        if v and v.uri:
            open(out, "wb").write(client.files.download(file=v.uri)); print("ok", out); sys.exit(0)
        print("no video", attempt, str(it)[:300], file=sys.stderr)
    except Exception as e:
        print("err", attempt, str(e)[:400], file=sys.stderr); time.sleep(10)
sys.exit(1)
