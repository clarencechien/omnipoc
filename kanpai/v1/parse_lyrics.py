import json,sys
L=[l.strip() for l in open(sys.argv[1],encoding="utf-8") if l.strip()]
out=[];sec=None;i=0
while i<len(L):
    if L[i].startswith("["): sec=L[i].strip("[]");i+=1;continue
    out.append({"section":sec,"ja":L[i],"romaji":L[i+1].strip("()"),"zh":L[i+2]});i+=3
json.dump(out,open(sys.argv[2],"w"),ensure_ascii=False,indent=1);print(len(out))
