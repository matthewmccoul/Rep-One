import fs from 'fs'; import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { GLTFAnimationPointerExtension } from '@needle-tools/three-animation-pointer';
const [glb, jsonp] = process.argv.slice(2); const exp = JSON.parse(fs.readFileSync(jsonp));
const buf = fs.readFileSync(glb); const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
const loader = new GLTFLoader(); loader.register(p => new GLTFAnimationPointerExtension(p));
const gltf = await new Promise((res, rej) => loader.parse(ab, '', res, rej));
const mats = {}; gltf.scene.traverse(o => { if (o.isSkinnedMesh) mats[o.material.name] = o.material; });
const mixer = new THREE.AnimationMixer(gltf.scene); let worst = 0, n = 0;
for (const [name, list] of Object.entries(exp)) {
  const clip = gltf.animations.find(a => a.name === name); mixer.stopAllAction(); const act = mixer.clipAction(clip); act.play();
  const pt = clip.tracks.filter(t => !/\.(position|quaternion|scale)$/.test(t.name)).length; let w = 0;
  for (const e of list) { mixer.setTime(e.t);
    for (const [m, rgba] of Object.entries(e.mats)) { const mat = mats[m]; if (!mat) continue; const d = Math.abs(mat.opacity - rgba[3]); w = Math.max(w, d); n++; } }
  console.log(`  '${name}': ${clip.tracks.length} tracks (${pt} non-transform), max |three.js material.opacity - generator alpha| = ${w.toExponential(2)}`); worst = Math.max(worst, w);
}
console.log(`THREE.JS OPACITY COMPARE ${worst < 1e-4 ? 'PASS' : 'FAIL'} (worst ${worst.toExponential(2)}, ${n} samples)`);
