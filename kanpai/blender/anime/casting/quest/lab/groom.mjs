// Headless, pinned JS/TS modules. No editor, browser, WebGPU or network.
import { readFileSync, writeFileSync } from 'node:fs';
import { registerHooks } from 'node:module';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { createHash } from 'node:crypto';

const [folder, study, ...actors] = process.argv.slice(2);
if (!actors.length) throw Error('Expected cache directory, study directory and actor(s)');
const path = rel => resolve(folder, rel);
const url = rel => pathToFileURL(path(rel)).href;
const project = 'mesh-2-hair/packages/plugin-mesh2hair/src/mesh2hair/';
for (const {repository, files} of JSON.parse(readFileSync(new URL('upstream.json', import.meta.url)))) {
  const name = repository.split('/')[1];
  if (!['mesh-2-hair', 'humanoit'].includes(name)) continue;
  for (const [file, sum] of Object.entries(files)) {
    if (createHash('sha256').update(readFileSync(path(name + '/' + file))).digest('hex') !== sum)
      throw Error('Source mismatch: ' + file);
  }
}
registerHooks({
  resolve(spec, context, next) {
    // The upstream TypeScript uses bundler-style relative specifiers.
    if (context.parentURL?.startsWith(url(project) + '/') && spec.startsWith('.') && !spec.endsWith('.ts'))
      return next(spec + '.ts', context);
    return next(spec, context);
  },
});

const T = await import(url('node_modules/three/build/three.module.js'));
const {eyeMotion} = await import(url('humanoit/src/portrait/eye-motion.js'));
const {createDefaultPipelineConfig} = await import(url(project + 'presets.ts'));
const stage = key => import(url(project + 'stages/' + key + '.ts'));
const {extractIntermediateSurface} = await stage('1_surfaceExtractor');
const {solveSurfaceFlowField} = await stage('2_flowFieldSolver');
const {segmentHairVolume} = await stage('3_regionSegmenter');
const {traceStrandCloud} = await stage('4_strandTracer');

function surface(root, positions, triangles, tint) {
  const bin = (name, ctor) => {
    const bytes = readFileSync(resolve(root, name + '.bin'));
    return new ctor(bytes.buffer, bytes.byteOffset, bytes.byteLength / 4);
  };
  const v = bin(positions, Float32Array);
  for (let i = 0; i < v.length; i += 3) {
    const y = v[i+1]; v[i+1] = v[i+2]; v[i+2] = -y;
  }
  const geometry = new T.BufferGeometry();
  geometry.setAttribute('position', new T.BufferAttribute(v, 3));
  geometry.setIndex(new T.BufferAttribute(bin(triangles, Uint32Array), 1));
  geometry.computeVertexNormals();
  return new T.Mesh(geometry, new T.MeshStandardMaterial({color: tint}));
}

for (const actor of actors) {
  const root = resolve(study, actor);
  const seed = ['Bob', 'Pony', 'Lead', 'Junior', 'Senior', 'Host'].indexOf(actor) + 1;
  if (!seed) throw Error('Unknown actor');
  const look = eyeMotion(seed * 721 + 55);
  const channels = [];
  for (let i = 0; i < 125; i++) {
    const {x, y, blink, squeeze, pupil} = look(1/25);
    channels.push([x, y, blink, squeeze, pupil]);
  }
  writeFileSync(resolve(root, 'eyes.json'), JSON.stringify(channels));

  const source = new T.Group();
  source.add(surface(root, 'face', 'skin', 0x00ff00), surface(root, 'hair', 'locks', 0x513525));
  const {segmentation, trace} = createDefaultPipelineConfig();
  Object.assign(segmentation, {
    characterArchetype: seed <= 2 ? 'female' : 'male',
    hairstyleType: actor === 'Pony' ? 'longFemale' : 'shortMedium',
    enableScalpHair: 'on', enableMustache: 'off', enableBeard: 'off',
    enableStubble: 'off', enableEyebrows: 'off', facialHairMode: 'none',
    useAccessoryKey: false,
  });
  Object.assign(trace, {
    seed: 396 + seed, strandCount: 1800, segments: 15, strandLength: .21,
    silhouetteLock: .91, curlAmount: .07, tipFlyaways: .06,
  });
  const mesh = extractIntermediateSurface(source, actor, .48);
  const field = solveSurfaceFlowField(mesh);
  const volume = segmentHairVolume(field, segmentation);
  const cloud = traceStrandCloud(field, volume, trace);
  const {positions, strandCount, pointsPerStrand, resolvedGenerationMethod} = cloud;
  if (!strandCount || positions.length !== strandCount * pointsPerStrand * 3 ||
      !positions.every(Number.isFinite) || cloud.strandGroupIds.some(id => id !== 0))
    throw Error('Invalid hair curves for ' + actor);
  // Invert the extractor's normalization and convert Y-up to Blender Z-up.
  const [u,v,w] = mesh.normalizationOffset, s = mesh.normalizationScale;
  for (let i = 0; i < positions.length; i += 3) {
    const y = positions[i+1];
    positions[i] = positions[i]/s - u;
    positions[i+1] = w - positions[i+2]/s;
    positions[i+2] = y/s - v;
  }
  const report = {actor, seed, strandCount, pointsPerStrand, resolvedGenerationMethod};
  writeFileSync(resolve(root, 'traced.bin'), positions);
  writeFileSync(resolve(root, 'traced.json'), JSON.stringify(report));
  console.log(report);
}
