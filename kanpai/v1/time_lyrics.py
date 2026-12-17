import json, numpy as np
bt=np.load("beats.npy"); bars=list(bt[::4])+[197.6]
B=lambda i: float(bars[i])
d=json.load(open("lines.json",encoding="utf-8"))
# (section, first_line_idx, n_lines, start_bar, end_bar)
plan=[("Intro",0,2,0,4),("V1",2,12,4,18),("Pre",14,2,18,23),("Ch",16,6,23,31),
      ("V2",22,12,31,47),("Shout",34,3,47,50),("V3",37,10,50,60),("Pre",47,2,60,64),("Ch",49,6,64,75),("Outro",55,2,80,len(bars)-1)]
out=[]
for name,i0,n,b0,b1 in plan:
    s,e=B(b0),B(b1); step=(e-s)/n
    for k in range(n):
        x=d[i0+k]; out.append({"start":round(s+k*step+0.1,2),"end":round(s+(k+1)*step-0.05,2),"ja":x["ja"],"zh":x["zh"],"sec":name})
assert len(out)==57
json.dump(out,open("timed.json","w"),ensure_ascii=False,indent=1)
for o in out: print(f'{o["start"]:6.1f}-{o["end"]:6.1f} {o["sec"]:5s} {o["ja"]}')
