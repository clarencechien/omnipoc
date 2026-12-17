import json, re, difflib
words=json.load(open("words.json")); lines=json.load(open("lines.json",encoding="utf-8"))
norm=lambda s: re.sub(r"[\s\W_]+","",s.lower())
tc=[];tt=[]
for s,e,w in words:
    s=float(s[:-1]); e=float(e[:-1]); w=norm(w)
    for k,ch in enumerate(w): tc.append(ch); tt.append(s+(e-s)*k/max(1,len(w)))
T="".join(tc)
lc=[];li=[]
for i,x in enumerate(lines):
    for ch in norm(x["ja"]): lc.append(ch); li.append(i)
L="".join(lc)
sm=difflib.SequenceMatcher(None,L,T,autojunk=False)
hit={}
for a,b,n in sm.get_matching_blocks():
    for k in range(n): hit.setdefault(li[a+k],[]).append(tt[b+k])
res=[]
for i,x in enumerate(lines):
    h=hit.get(i,[]); n=len(norm(x["ja"]))
    res.append({"i":i,"start":round(min(h),2) if h else None,"end":round(max(h),2) if h else None,"cov":round(len(h)/n,2),"ja":x["ja"]})
json.dump(res,open("align_t1.json","w"),ensure_ascii=False,indent=1)
for r in res: print(f'{r["i"]:2d} {r["start"]} {r["end"]} cov={r["cov"]} {r["ja"]}')
print("transcript:",T[:3000])
