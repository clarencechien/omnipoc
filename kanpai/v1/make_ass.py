# usage: make_ass.py timed.json out.ass   (timed.json: list of {start,end,ja,zh})
import json,sys
def ts(t): h=int(t//3600); m=int(t%3600//60); s=t%60; return f"{h}:{m:02d}:{s:05.2f}"
d=json.load(open(sys.argv[1],encoding="utf-8"))
hdr="""[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: JA,IPAGothic,44,&H00F0F8FF,&H000000FF,&H00101830,&H80000000,1,0,0,0,100,100,2,0,1,3,2,2,40,40,74,1
Style: ZH,WenQuanYi Zen Hei,32,&H00A8E0FF,&H000000FF,&H00101830,&H80000000,0,0,0,0,100,100,1,0,1,2.5,2,2,40,40,30,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
ev=[]
for x in d:
    a,b=ts(x["start"]),ts(x["end"]); f="{\\fad(150,150)}"
    ev.append(f"Dialogue: 0,{a},{b},JA,,0,0,0,,{f}{x['ja']}"); ev.append(f"Dialogue: 0,{a},{b},ZH,,0,0,0,,{f}{x['zh']}")
open(sys.argv[2],"w",encoding="utf-8").write(hdr+"\n".join(ev)+"\n")
