import os, json, time
from google import genai
from google.genai import types
c=genai.Client(api_key=os.environ["gemini_key"],http_options=types.HttpOptions(api_version="v1beta",timeout=600_000))
f=c.files.upload(file="audio/song.mp3",config={"mime_type":"audio/mpeg"})
while f.state and f.state.name=="PROCESSING": time.sleep(2); f=c.files.get(name=f.name)
vocab=["乾杯","とりあえず生","采配","丸投げ","終電","経験値","ヴィンテージ","勲章","未完成","四十代","ごちそうさま","Level up","Happy Birthday to me","もう一杯","行きつけ","夜勤","健康診断","老眼","肩書き"]
it=c.interactions.create(model="gemini-transcribe-1",input=[{"type":"audio","uri":f.uri,"mime_type":"audio/mpeg"}],
  generation_config={"transcription_config":{"mode":{"type":"verbatim","timestamp_granularities":["word"]},"custom_vocabulary":vocab}})
d=it.model_dump(mode="json"); json.dump(d,open("transcribe1_raw.json","w"),ensure_ascii=False)
words=[]
for st in d.get("steps") or []:
    for ct in st.get("content") or []:
        for a in ct.get("annotations") or []:
            if a.get("type")=="word_info": words.append((a.get("start_offset"),a.get("end_offset"),a.get("text")))
json.dump(words,open("words.json","w"),ensure_ascii=False); print(len(words)); print(words[:5])
