"use strict";
// Orthographic close-ups of the mesh stream in the review. Raw RGBA on stdout.
const { readFileSync } = require("node:fs");
const { once } = require("node:events");
const { unpack, drawMesh } = require("./grip_raster.cjs");

function cameras(meta) {
  const s = meta.side === ".R" ? 1 : -1;
  const r = meta.radius;
  // The long sleeve ends farther down Senior's forearm. Keep the trimmed
  // edge of the skin under that sleeve outside the macro view.
  const cuff = meta.name === "Senior";
  return [
    {
      layer: "fibres", which: "relief", pitch: 0.32,
      yaw: s > 0 ? Math.PI + 0.35 : -0.35,
      origin: [-15 * s, cuff ? -10 : 2.35 * r, cuff ? 9 : -3],
      frameSize: r * (cuff ? 12 : r > 12 ? 12.9 : 10.5),
    },
    {
      layer: "final", which: "palm", xray: true, pitch: -0.06,
      yaw: s > 0 ? -0.70 : Math.PI + 0.70,
      origin: [0, -r * 6.55, -4],
      frameSize: r * (r > 12 ? 11.8 : 10.7),
    },
  ];
}

// Check the seven support points computed by the load solver against the
// footprint rasterized independently from the final surface triangles.
function checkSupports(view, supports) {
  const { origin, yaw, pitch, canvas, frameSize, contactMap } = view;
  const { width, height } = canvas;
  const ca = Math.cos(yaw), sa = Math.sin(yaw);
  const scale = height / frameSize;
  if (supports.length !== 7) throw Error("Missing post supports");
  for (const center of supports) {
    const [x, y, z] = center.map((p, i) => p - origin[i]);
    const u = Math.round((y * ca - x * sa) * scale + width / 2);
    const v = Math.round(((x * ca + y * sa) * Math.sin(pitch) - z * Math.cos(pitch)) * scale + height * 0.53);
    if (u < 3 || v < 3 || u + 3 >= width || v + 3 >= height) throw Error("Cropped contact");
    let peak = 0;
    for (let j = -3; j <= 3; j++) {
      for (let i = -3; i <= 3; i++) {
        peak = Math.max(peak, contactMap[(v + j) * width + u + i]);
      }
    }
    if (peak < 0.35) throw Error("Missing active contact in projection");
  }
}

async function render() {
  const info = JSON.parse(readFileSync(0, "utf8"));
  const { meta, frames, centers, width, height } = info;
  if (!meta.layers || meta.layers.components !== 7 || !frames.length) {
    throw Error("Expected the three-state capture");
  }
  const geometry = await unpack(info);
  const bitmap = { data: new Uint8ClampedArray(width * height * 4) };
  const depth = new Float32Array(width * height);
  const common = { geometry, canvas: {width, height}, bitmap, depth, zoom: 1, selected: -1, handle: false };
  const views = cameras(meta).map(camera => ({
    ...common, ...camera, contactMap: camera.xray ? new Float32Array(width * height) : null,
  }));
  for (const i of frames) {
    if (!Number.isInteger(i) || i < 1 || i > meta.frames) throw Error("Invalid frame");
    for (const view of views) {
      depth.fill(-Infinity);
      bitmap.data.fill(0);
      const { contactMap } = view;
      if (contactMap) contactMap.fill(0);
      const pose = geometry.surface(view.layer, i - 1);
      drawMesh(view, pose, geometry.skin, 0, 4, false);
      if (contactMap) {
        checkSupports(view, centers[i - 1]);
        // Make the contact behind the fingers visible through the skin.
        for (let k = 0; k < contactMap.length; k++) {
          const s = contactMap[k];
          if (s <= 0) continue;
          const h = s * s * (3 - 2 * s), d = bitmap.data, p = k * 4;
          d[p] = d[p] * (1 - h) + 255 * h;
          d[p + 1] = d[p + 1] * (1 - h) + 225 * h;
          d[p + 2] = d[p + 2] * (1 - h) + 53 * h;
        }
      }
      if (!process.stdout.write(Buffer.from(bitmap.data))) await once(process.stdout, "drain");
    }
  }
}
render().catch(error => { console.error(error); process.exitCode = 1; });
