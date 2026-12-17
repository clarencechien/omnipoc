import json
a=json.load(open("align_t1.json",encoding="utf-8")); lines=json.load(open("lines.json",encoding="utf-8"))
st={r["i"]:r["start"] for r in a}; en={r["i"]:r["end"] for r in a}
st[1],en[1]=6.24,10.8
for i in range(2,11): st[i]=round(41.26-(11-i)*2.37,2); en[i]=round(st[i]+2.25,2)
st[22],en[22]=80.36,82.8
st[34],en[34]=108.48,109.45; st[35],en[35]=109.48,110.55; st[36],en[36]=110.56,117.0
st[55],en[55]=178.33,182.7; st[56],en[56]=182.72,185.4
out=[{"i":i,"start":st[i],"end":en[i],"section":x["section"],"ja":x["ja"],"zh":x["zh"]} for i,x in enumerate(lines)]
for k in range(len(out)-1): assert out[k]["start"]<out[k+1]["start"], k
json.dump(out,open("timeline_v2.json","w"),ensure_ascii=False,indent=1)
def mmss(t): return f"{int(t//60)}:{t%60:04.1f}"
for o in out: print(f'{mmss(o["start"])}-{mmss(o["end"])} {o["section"]:9s} {o["ja"]}')
