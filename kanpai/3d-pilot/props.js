import * as T from "three";
const MAT={}; export const M=c=>MAT[c]||(MAT[c]=new T.MeshLambertMaterial({color:c}));
const EDGE=new T.LineBasicMaterial({color:0x1a1a1a});
export function edged(mesh){const e=new T.LineSegments(new T.EdgesGeometry(mesh.geometry,30),EDGE);mesh.add(e);return mesh}
export function box(p,w,h,d,x,y,z,c,edges=true){const m=new T.Mesh(new T.BoxGeometry(w,h,d),M(c));m.position.set(x,y+h/2,z);if(edges)edged(m);p.add(m);return m}
export function cyl(p,rt,rb,h,x,y,z,c,seg=20,edges=true){const m=new T.Mesh(new T.CylinderGeometry(rt,rb,h,seg),M(c));m.position.set(x,y+h/2,z);if(edges)edged(m);p.add(m);return m}
function grp(p,x,z,rot=0){const g=new T.Group();g.position.set(x,0,z);g.rotation.y=rot;p.add(g);return g}
// office swivel chair: seat, backrest, post, 5-star base
export function officeChair(p,x,z,rot=0,c=0x3a4a66){const g=grp(p,x,z,rot); const fr=0x2a2a2a;
  // 5-star base with casters
  for(let i=0;i<5;i++){const a=i*Math.PI*2/5;const l=new T.Mesh(new T.BoxGeometry(0.035,0.03,0.28),M(fr));l.position.set(Math.sin(a)*0.14,0.06,Math.cos(a)*0.14);l.rotation.y=a;g.add(l);
    const w=new T.Mesh(new T.SphereGeometry(0.025,8,6),M(0x111111));w.position.set(Math.sin(a)*0.27,0.025,Math.cos(a)*0.27);g.add(w);}
  cyl(g,0.022,0.022,0.33,0,0.07,0,0x777777,10,false);                      // gas lift
  const seat=new T.Mesh(new T.CylinderGeometry(0.235,0.235,0.07,24),M(c));seat.scale.z=0.95;seat.position.set(0,0.43,0.02);edged(seat);g.add(seat); // rounded seat
  box(g,0.04,0.36,0.03,0,0.42,-0.2,fr,false);                                // spine
  const back=new T.Mesh(new T.CylinderGeometry(0.2,0.2,0.05,24),M(c));back.rotation.x=Math.PI/2;back.scale.set(1,1,1.05);back.position.set(0,0.82,-0.22);back.scale.y=1;edged(back);g.add(back); // oval backrest
  back.scale.set(1.0,1,0.95);
  for(const s of [-1,1]){box(g,0.03,0.2,0.03,s*0.22,0.46,0.0,fr,false);box(g,0.05,0.025,0.26,s*0.22,0.66,0.02,fr,false);} // armrests
  return g}
export function stool(p,x,z,c=0x8a5a3a){const g=grp(p,x,z);cyl(g,0.18,0.18,0.06,0,0.42,0,c);
  for(const [a,b] of [[-.1,-.1],[.1,-.1],[-.1,.1],[.1,.1]]) box(g,0.04,0.42,0.04,a,0,b,c,false); return g}
export function woodChair(p,x,z,rot=0,c=0x6b4a2a){const g=grp(p,x,z,rot);box(g,0.42,0.05,0.42,0,0.43,0,c);box(g,0.42,0.45,0.05,0,0.48,-0.19,c);
  for(const [a,b] of [[-.18,-.18],[.18,-.18],[-.18,.18],[.18,.18]]) box(g,0.04,0.43,0.04,a,0,b,c,false); return g}
// steel office desk with drawers, monitor, keyboard
export function desk(p,x,z,rot=0,{monitor=true,lamp=false,c=0xd9d6cc}={}){const g=grp(p,x,z,rot);
  box(g,1.4,0.04,0.7,0,0.7,0,c); box(g,0.45,0.7,0.66,0.45,0,0,c); box(g,0.04,0.7,0.66,-0.68,0,0,c);
  for(const y of [0.08,0.3,0.5]) box(g,0.4,0.01,0.01,0.45,y+0.1,0.335,0x888888,false);
  if(monitor){box(g,0.06,0.25,0.06,0,0.74,-0.2,0x333333);box(g,0.55,0.34,0.04,0,0.95,-0.2,0x1c1c1c);box(g,0.45,0.02,0.15,0,0.74,0.05,0x444444);}
  if(lamp) paperLamp(g,0.5,0.74,-0.15); return g}
export function paperLamp(p,x,y,z){const g=new T.Group();g.position.set(x,y,z);p.add(g);cyl(g,0.05,0.07,0.03,0,0,0,0x5a3a20,12);
  const s=new T.Mesh(new T.SphereGeometry(0.12,20,14),new T.MeshBasicMaterial({color:0xfff1c8}));s.scale.y=1.15;s.position.y=0.2;g.add(s);
  for(let i=-2;i<=2;i++){const r=new T.Mesh(new T.TorusGeometry(Math.sqrt(1-(i/2.6)**2)*0.12,0.004,6,24),new T.MeshBasicMaterial({color:0xc8a878}));r.rotation.x=Math.PI/2;r.position.y=0.2+i*0.05;g.add(r)} return g}
export function longTable(p,x,z,w,d,rot=0,c=0xa86b3c){const g=grp(p,x,z,rot);box(g,w,0.06,d,0,0.7,0,c);
  for(const [a,b] of [[-1,-1],[1,-1],[-1,1],[1,1]]) box(g,0.07,0.7,0.07,a*(w/2-0.08),0,b*(d/2-0.08),c); return g}
// window wall segment: frame + mullions + glass, with outside scene behind
export function windowWall(p,x,z,len,{rotY=0,sill=0.9,top=2.4,glass=0xbfe3ff,frame=0x7a6a5a,panes=4}={}){const g=grp(p,x,z,rotY);
  box(g,len,sill,0.12,0,0,0,0xe8e2d4); box(g,len,2.8-top,0.12,0,top,0,0xe8e2d4);
  const gl=new T.Mesh(new T.PlaneGeometry(len,top-sill),new T.MeshBasicMaterial({color:glass}));gl.position.set(0,(sill+top)/2,-0.02);g.add(gl);
  for(let i=0;i<=panes;i++) box(g,0.06,top-sill,0.08,-len/2+i*len/panes,sill,0,frame);
  box(g,len,0.06,0.1,0,sill,0,frame); box(g,len,0.06,0.1,0,top-0.06,0,frame); return g}
export function whiteboard(p,x,z,rot=0){const g=grp(p,x,z,rot);box(g,1.8,1.1,0.04,0,0.9,0,0xfafafa);box(g,1.86,0.04,0.08,0,0.86,0.02,0x999999);
  for(const a of [-0.85,0.85]){box(g,0.04,2.0,0.04,a,0,0.05,0x999999);box(g,0.04,0.04,0.5,a,0.05,0.05,0x999999);} return g}
export function waterCooler(p,x,z){const g=grp(p,x,z);box(g,0.32,1.0,0.32,0,0,0,0xf0f0f0);cyl(g,0.13,0.13,0.4,0,1.0,0,0x8fc8f0);return g}
export function cabinet(p,x,z,rot=0){const g=grp(p,x,z,rot);box(g,0.9,1.9,0.45,0,0,0,0xc8ccca);box(g,0.01,1.85,0.01,0,0.02,0.23,0x555555,false);return g}
export function door(p,x,z,rot=0){const g=grp(p,x,z,rot);box(g,0.95,2.1,0.05,0,0,0,0x8a5a3a);box(g,0.4,0.5,0.01,0,1.3,0.03,0xd0e0e8);cyl(g,0.03,0.03,0.02,0.38,1.0,0.04,0xcccccc,8);return g}
export function mug(p,x,y,z){const g=new T.Group();g.position.set(x,y,z);p.add(g);cyl(g,0.05,0.05,0.14,0,0,0,0xf2b632,12);cyl(g,0.051,0.051,0.03,0,0.14,0,0xffffff,12,false);
  const h=new T.Mesh(new T.TorusGeometry(0.035,0.01,6,12,Math.PI),M(0xdddddd));h.rotation.z=-Math.PI/2;h.position.set(0.055,0.07,0);g.add(h);return g}
export function hangingLantern(p,x,y,z,c=0xff4422){const g=new T.Group();g.position.set(x,y,z);p.add(g);
  const s=new T.Mesh(new T.CylinderGeometry(0.22,0.22,0.5,20),new T.MeshBasicMaterial({color:c}));g.add(s);
  cyl(g,0.12,0.12,0.05,0,0.25,0,0x222222,16);cyl(g,0.12,0.12,0.05,0,-0.3,0,0x222222,16);box(g,0.01,0.5,0.01,0,0.27,0,0x222222,false);return g}
// person: legs/torso/arms/head/hair; pose 'stand'|'sit'; arm 'down'|'up'|'forward'
export function person(p,x,z,{rot=0,pose="stand",shirt=0x24324f,pants=0x2a2f3a,hair="short",hairC=0x222222,skin=0xf0c8a0,glasses=false,arm="down",armR=null,scale=1}={}){
  const g=grp(p,x,z,rot); g.scale.setScalar(scale); const sit=pose==="sit"; const hip=sit?0.45:0.85;
  if(sit){box(g,0.14,0.45,0.14,-0.1,0,0.38,pants);box(g,0.14,0.45,0.14,0.1,0,0.38,pants);box(g,0.36,0.14,0.45,0,0.45,0.15,pants);}
  else{box(g,0.14,0.85,0.16,-0.1,0,0,pants);box(g,0.14,0.85,0.16,0.1,0,0,pants);}
  box(g,0.42,0.6,0.24,0,hip,0,shirt);
  const armMesh=(side,mode)=>{const a=new T.Group();a.position.set(side*0.27,hip+0.56,0);g.add(a);box(a,0.11,0.55,0.11,0,-0.55,0,shirt);
    if(mode==="up")a.rotation.x=Math.PI*0.85; else if(mode==="forward")a.rotation.x=-Math.PI*0.45; else if(mode==="toast")a.rotation.x=-Math.PI*0.7;
    if(mode==="toast"){mug(a,0,-0.62,0.05)} return a};
  armMesh(-1,arm); armMesh(1,armR||arm);
  const hy=hip+0.6+0.2; const hd=new T.Mesh(new T.SphereGeometry(0.15,20,16),M(skin));hd.scale.y=1.12;hd.position.set(0,hy,0);g.add(hd);
  const hm=M(hairC); const cap=new T.Mesh(new T.SphereGeometry(0.158,20,16,0,Math.PI*2,0,Math.PI*0.55),hm);cap.position.set(0,hy+0.01,-0.01);g.add(cap);
  if(hair==="bob"){const b=new T.Mesh(new T.CylinderGeometry(0.17,0.18,0.2,20,1,true,Math.PI*0.25,Math.PI*1.5),hm);b.position.set(0,hy-0.05,0);b.rotation.y=Math.PI;g.add(b)}
  if(hair==="ponytail"){cyl(g,0.04,0.06,0.25,0,hy-0.15,-0.17,hairC,10)}
  if(hair==="headband"){cyl(g,0.162,0.162,0.05,0,hy+0.05,0,0xffffff,20)}
  if(glasses){const gm=new T.MeshBasicMaterial({color:0x111111});for(const s of [-1,1]){const r=new T.Mesh(new T.TorusGeometry(0.045,0.008,6,16),gm);r.position.set(s*0.055,hy,0.15);g.add(r)}}
  return g}
