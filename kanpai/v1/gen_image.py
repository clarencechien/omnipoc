import os, sys, json, base64, requests, argparse
p = argparse.ArgumentParser(); p.add_argument("prompt"); p.add_argument("out"); p.add_argument("--ref", action="append", default=[])
p.add_argument("--model", default="gemini-3-pro-image"); p.add_argument("--aspect", default="16:9")
a = p.parse_args()
parts = [{"inline_data": {"mime_type": "image/png", "data": base64.b64encode(open(r,"rb").read()).decode()}} for r in a.ref]
parts.append({"text": a.prompt})
body = {"contents":[{"parts":parts}], "generationConfig":{"responseModalities":["IMAGE"], "imageConfig":{"aspectRatio":a.aspect, "imageSize":"2K"}}}
for attempt in range(3):
    r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{a.model}:generateContent", headers={"x-goog-api-key":os.environ["gemini_key"]}, json=body, timeout=300)
    d = r.json()
    try:
        for part in d["candidates"][0]["content"]["parts"]:
            if "inlineData" in part:
                open(a.out,"wb").write(base64.b64decode(part["inlineData"]["data"])); print("ok", a.out); sys.exit(0)
    except Exception: pass
    print("retry", attempt, json.dumps(d)[:400], file=sys.stderr)
sys.exit(1)
