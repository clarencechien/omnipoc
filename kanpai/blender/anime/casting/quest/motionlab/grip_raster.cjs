"use strict";
// Shared by the standalone viewer and the slow-motion CPU edit.
const clamp=(v,lo,hi)=>Math.max(lo,Math.min(hi,v));
async function unpack(info){
  if(!globalThis.DecompressionStream) throw Error("請使用支援離線解壓縮的新版瀏覽器。");
  const m=info.meta;
  const source=atob(info.payload),compressed=new Uint8Array(source.length);
  for(let k=0;k<source.length;k++)compressed[k]=source.charCodeAt(k);
  const buffer=await new Response(new Blob([compressed]).stream().pipeThrough(new DecompressionStream("deflate"))).arrayBuffer();
  let cursor=0;
  function take(type,count){
    const part=new type(buffer,cursor,count);
    cursor=(cursor+part.byteLength+3)&~3;
    return part;
  }
  const n=m.vertex_count,v=n*4,base=take(Float32Array,v);
  const skin=take(Uint16Array,3*m.face_count),group=take(Uint8Array,n);
  const bar=take(Float32Array,3*m.handle_count),handle=take(Uint16Array,3*m.handle_faces);
  const delta=take(Int16Array,v*(m.frames-1)),poses=new Float32Array(v*m.frames);
  const stride=n*7;
  const offset=m.layers?take(Int16Array,stride*m.frames):null;
  if(cursor!==m.bytes||cursor!==buffer.byteLength)throw Error("網格資料不完整。");
  if(offset)for(let i=stride;i<offset.length;i++)offset[i]+=offset[i-stride];
  poses.set(base);
  const shift=new Int32Array(v);
  for(let i=0,ix=0;i<delta.length;i++){
    shift[ix]+=delta[i];poses[i+v]=base[ix]+shift[ix]/m.scale;
    if(++ix===v)ix=0;
  }
  const scratch=new Float32Array(v);
  function surface(phase,i){
    if(!offset||phase==="final")return poses.subarray(i*v,(i+1)*v);
    const bone=phase==="rig",field=bone?0:3;
    for(let k=0;k<n;k++){
      const src=i*v+k*4, dest=k*4, delta=i*stride+k*7;
      for(let axis=0;axis<3;axis++){
        scratch[dest+axis]=poses[src+axis]+offset[delta+field+axis]/m.scale;
      }
      scratch[dest+3]=bone?0:offset[delta+6]/m.scale;
    }
    return scratch;
  }
  return {n,v,poses,surface,skin,group,bar,handle,r:m.radius,points:new Float32Array(6*Math.max(n,m.handle_count)),
          normals:new Float32Array(3*Math.max(n,m.handle_count))};
}

// Orthographic CPU rasterizer in handle space. The signed displacement
// is a per-point Blender attribute, not a distance from the first pose.
function drawMesh(view,vertices,faces,off,stride,glass){
  const {geometry,canvas,bitmap,depth,yaw,pitch,origin,frameSize,zoom,selected,layer,which}=view;
  const {points:p,normals:n,group,r:radius}=geometry;
  const count=glass?vertices.length/3:geometry.n;
  const w=canvas.width,h=canvas.height,pixels=bitmap.data;
  const ca=Math.cos(yaw),sa=Math.sin(yaw),ce=Math.cos(pitch),se=Math.sin(pitch);
  const scale=h/frameSize*zoom;
  const solo=selected>=0&&!glass,hotspots=!glass&&which!=="relief"&&!view.handle;
  const xray=view.contactMap;
  n.fill(0);
  for(let f=0;f<faces.length;f+=3){
    const a=off+faces[f]*stride,b=off+faces[f+1]*stride,c=off+faces[f+2]*stride;
    const ux=vertices[b]-vertices[a],uy=vertices[b+1]-vertices[a+1],uz=vertices[b+2]-vertices[a+2];
    const vx=vertices[c]-vertices[a],vy=vertices[c+1]-vertices[a+1],vz=vertices[c+2]-vertices[a+2];
    const x=uy*vz-uz*vy,y=uz*vx-ux*vz,z=ux*vy-uy*vx;
    for(let k=f;k<f+3;k++){
      const i=faces[k]*3;
      n[i]+=x;n[i+1]+=y;n[i+2]+=z;
    }
  }
  for(let i=0;i<count;i++){
    const ix=off+i*stride,m=i*3,j=i*6;
    const x=vertices[ix]-origin[0],y=vertices[ix+1]-origin[1],z=vertices[ix+2]-origin[2];
    const f=x*ca+y*sa;
    p[j]=(y*ca-x*sa)*scale+w*.5;
    p[j+1]=(f*se-z*ce)*scale+h*.53;
    p[j+2]=f*ce+z*se;
    const inv=1/Math.max(1e-7,Math.sqrt(n[m]*n[m]+n[m+1]*n[m+1]+n[m+2]*n[m+2]));
    const axis=n[m]*ca+n[m+1]*sa;
    const nx=(n[m+1]*ca-n[m]*sa)*inv,ny=(n[m+2]*ce-axis*se)*inv;
    const nz=(axis*ce+n[m+2]*se)*inv;
    const fill=Math.max(0,.8*nx+.56*ny-.21*nz);
    const key=Math.max(0,-.50*nx+.61*ny+.61*nz);
    const light=.39+.62*key+.1*ny+.2*fill;
    const edge=Math.pow(Math.max(0,1-Math.abs(nz)),3);
    const spec=Math.pow(Math.max(0,-.28*nx+.34*ny+.896*nz),glass?38:21)*(glass?186:29);
    let red=224,green=150,blue=105;
    if(glass){
      red=80;green=171;blue=185;
    }else if(which==="relief"){
      const d=clamp(vertices[ix+3]/1.5,-1,1),amount=Math.sqrt(Math.abs(d));
      red=201+amount*(d>0?54:-153);
      green=195+amount*(d>0?-104:-41);
      blue=181+amount*(d>0?-143:69);
    }
    const rim=edge*(glass?117:44);
    p[j+3]=red*light+spec+.63*rim;
    p[j+4]=green*light+spec+rim;
    p[j+5]=blue*light+spec+1.35*rim+12*fill;
  }
  for(let f=0;f<faces.length;f+=3){
    const i=faces[f],j=faces[f+1],k=faces[f+2];
    if(solo&&group[i]!==selected&&group[j]!==selected&&group[k]!==selected)continue;
    const a=i*6,b=j*6,c=k*6;
    const ax=p[a],ay=p[a+1],bx=p[b],by=p[b+1],cx=p[c],cy=p[c+1];
    const l=Math.max(0,Math.ceil(Math.min(ax,bx,cx))),r=Math.min(w-1,Math.floor(Math.max(ax,bx,cx)));
    const top=Math.max(0,Math.ceil(Math.min(ay,by,cy))),bot=Math.min(h-1,Math.floor(Math.max(ay,by,cy)));
    if(l>r||top>bot)continue;
    const ux=bx-ax,uy=by-ay,vx=cx-ax,vy=cy-ay;
    const det=ux*vy-uy*vx;
    if(Math.abs(det)<1e-7)continue;
    const du=vy/det,dv=-uy/det;
    const ia=off+i*stride,ib=off+j*stride,ic=off+k*stride;
    for(let y=top;y<=bot;y++){
      let u=(l-ax)*du-(y-ay)*vx/det,v=(l-ax)*dv+(y-ay)*ux/det;
      for(let x=l,index=y*w+l;x<=r;x++,index++,u+=du,v+=dv){
        if(u<-.00001||v<-.00001||u+v>1.00001)continue;
        const t=1-u-v;
        const z=t*p[a+2]+u*p[b+2]+v*p[c+2];
        if(xray){
          // Front projection of all contacts, including those hidden by fingers.
          // Choose the closest point to the post along this ray.
          const sx=vertices[ia]*t+vertices[ib]*u+vertices[ic]*v;
          const sy=vertices[ia+1]*t+vertices[ib+1]*u+vertices[ic+1]*v;
          const gap=Math.sqrt(sx*sx+sy*sy)-radius;
          if(gap<.52)xray[index]=Math.max(xray[index],clamp((.52-gap)/.37,0,1));
        }
        if(z<=depth[index])continue;
        depth[index]=z;
        const px=index*4;
        pixels[px]=t*p[a+3]+u*p[b+3]+v*p[c+3];
        pixels[px+1]=t*p[a+4]+u*p[b+4]+v*p[c+4];
        pixels[px+2]=t*p[a+5]+u*p[b+5]+v*p[c+5];
        // Recompute distance on the curved contact band at each sample.
        // Linear interpolation of the distances misses chord interiors.
        if(hotspots&&!xray){
          const sx=vertices[ia]*t+vertices[ib]*u+vertices[ic]*v;
          const sy=vertices[ia+1]*t+vertices[ib+1]*u+vertices[ic+1]*v;
          const gap=Math.sqrt(sx*sx+sy*sy)-radius;
          if(gap<.52){
            const s=clamp((.52-gap)/.37,0,1);
            const h=s*s*(3-2*s);
            const inside=gap<0&&layer!=="final";
            pixels[px]=pixels[px]*(1-h)+255*h;
            pixels[px+1]=pixels[px+1]*(1-h)+(inside?62:225)*h;
            pixels[px+2]=pixels[px+2]*(1-h)+53*h;
          }
        }
        pixels[px+3]=255;
      }
    }
  }
}

if(typeof module!=="undefined"&&module.exports)module.exports={unpack,drawMesh};
