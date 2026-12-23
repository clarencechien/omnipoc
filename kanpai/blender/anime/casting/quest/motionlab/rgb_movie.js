// Draw the printable 16:9 version with the same coordinates as the offline viewer.
const reel = document.createElement("canvas");
reel.width = 1920;
reel.height = 1080;
const pen = reel.getContext("2d", {alpha: false});
const white = "#f9f4e8", steel = "#acc6cf", rule = "#334e5c";
const sections = [
  ["拍手時，兩手靠得多近？", "雙腕間距", "mm", "側面", "腕距能看出拍手的節奏。", "是否碰到，還要查掌面和手指。"],
  ["加上角色肩寬和手臂 IK", "雙腕間距", "mm", "側面", "修正後，開合幅度更接近原版。", "三次拍合中有兩次慢了一格。"],
  ["跟拍走路，腳步還原了多少？", "左腳踝比右腳踝靠前", "mm", "側面", "正值表示左腳在前。", "兩條線過零時，兩腳前後交換。"],
  ["定機拍攝，左右腳認反了", "左踝的水平位置", "px", "斜側面", "看最後四格的鞋子。", "左腳踝的標記跳到了右腳。"],
  ["沿用同一段畫面，校正左右標記", "左踝的水平位置", "px", "斜側面", "只交換左右小腿到腳趾的標記。", "再比較模型推算的立體位置。"]
];
function words(str,x,y,px,ink=white,weight=500,align="left",max=1920) {
  pen.font = weight + ' ' + px + 'px "Noto Sans CJK TC", sans-serif';
  pen.fillStyle = ink;
  pen.textAlign = align;
  if (pen.measureText(str).width > max) throw new Error("Overflow: " + str);
  pen.fillText(str,x,y);
}
function chartPair(take,i) {
  if (take.view==='fixed') return [take.original,take.detected].map(rows=>rows.map(p=>p[10][0]));
  if (take.view==='follow') return [take.actual,take.predicted].map(rows=>rows.map(p=>p[11][1]-p[10][1]));
  return [take.actual,take.predicted].map(rows=>rows.map(p=>dist(p[4],p[5])));
}
function curves(rows,f) {
  const l=1416,r=1864,b=657,t=455;
  const lo=50*Math.floor(Math.min(0,...rows.flat())/50);
  const hi=50*Math.ceil(Math.max(50,...rows.flat())/50);
  const point=(j,val)=>[l+(r-l)*j/(rows[0].length-1),b-(b-t)*(val-lo)/(hi-lo)];
  for(const v of new Set([hi,0,lo])) {
    const y=point(0,v)[1];
    path(pen,[l,y],[r,y],rule,2);
    words(v.toString(),l-12,y+8,23,steel,500,"right",72);
  }
  const xx=point(f,0)[0];
  path(pen,[xx,t],[xx,b],"#839fa9",2);
  rows.forEach((row,k)=>{
    pen.setLineDash(k?[]:[11,7]);
    pen.beginPath();
    row.forEach((v,j)=>pen.lineTo(...point(j,v)));
    pen.lineWidth=4;
    pen.strokeStyle=colors[k];
    pen.stroke();
    dot(pen,point(f,row[f]),k?7:12,colors[k],k?0:4);
  });
}
function drawTake([i,f,speed]) {
  if (selected!==i) change(i);
  const take=data[i], rows=chartPair(take,i);
  const [title,part,unit,view,one,two]=sections[i];
  pen.fillStyle="#0e1b24";
  pen.fillRect(0,0,1920,1080);
  words("乾杯クエスト    /    GEM-X   單機位動作測試",56,62,27,steel);
  words(title,52,132,50,white,700,"left",1250);
  for (let k=0;k<2;k++) {
    const x=1400+242*k;
    dot(pen,[x,95],k?10:12,colors[k],k?0:5);
    words(["原骨架",take.paired?"校正後":"模型估計"][k],x+30,106,33,colors[k],600);
  }
  path(pen,[52,165],[1868,165],rule,2);
  const y=237,scale=.8;
  const thumb=i===0 && speed!=="原速";
  words(take.shot+"　/　"+(thumb?"放大拇指":take.title),52,215,31,white,600);
  words("第 "+(f+take.first)+" 格",692,215,28,steel,500,"right");
  const oblique = (take.view==="clap" && speed==="原速") || take.view==="fixed";
  words("3D 骨架　/　"+(oblique?"斜側面":view),714,215,31,white,600);
  words(speed,1274,215,28,steel,500,"right");
  $("which").value=i<2?3:6;
  if(thumb)paintTips($("image").getContext("2d"),take,f,panels[i][f],"thumb");
  else paintImage($("image").getContext("2d"),take,f,panels[i][f]);
  paintSpace($("space").getContext("2d"),take,f,oblique?43:90);
  pen.drawImage($("image"),52,y,800*scale,900*scale);
  pen.drawImage($("space"),714,y,700*scale,900*scale);
  words(part,1344,250,39,white,600,"left",530);
  for (let k=0;k<2;k++) {
    const x=1344+270*k;
    words(String(Math.round(rows[k][f]))+" "+unit,x,358,53,colors[k],700,"left",257);
  }
  curves(rows,f);
  const err=take.e3[f];
  const distance=i<3?average(i<2?err.slice(4):err.slice(10)):err[10];
  words(["兩腕","兩腕","兩踝","左踝","左踝"][i]+" 3D 位置誤差"+(i<3?"均值":""),1344,743,28,steel);
  words(distance.toFixed(1)+" mm",1866,743,34,white,600,"right");
  path(pen,[1344,788],[1866,788],rule,2);
  words(one,1344,864,30,white,500,"left",532);
  words(two,1344,919,30,white,500,"left",532);
  if (take.feet && f<take.feet.intervals) {
    const {observed,estimated}=take.feet.timeline;
    const side=([l,r])=>l?(r?"雙腳":"左腳"):(r?"右腳":"無");
    const a=side(observed[f]), b=side(estimated[f]);
    words("鞋底距地面 ≤ 3 mm　"+a,52,1030,27,colors[0],500,"left",440);
    words("模型支撐提示　"+b,514,1030,27,colors[1],500,"left",375);
    if(a!==b) words("需檢查",900,1030,26,"#ff9783",600,"left",130);
  } else {
    words(i<2?"左圖裁切原片中央，推論使用完整影格。":"兩種拍法使用相同角色和步態。",52,1030,27,steel);
  }
  words("自製動畫回推    /    已知鏡頭參數    /    25 fps",1866,1030,25,steel,500,"right");
  return reel.toDataURL("image/jpeg",.96).split(",")[1];
}
