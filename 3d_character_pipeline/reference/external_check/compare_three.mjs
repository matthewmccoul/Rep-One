// usage: node compare_three.mjs file.glb dump_dir  -> plays each animation with three.js' AnimationMixer at the dumped times and compares
// three's CPU-skinned vertex positions with the generator's (an INDEPENDENT implementation of glTF skinning + animation).
import fs from 'fs'; import path from 'path'; import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
const [glb, dump] = process.argv.slice(2); const meta = JSON.parse(fs.readFileSync(path.join(dump, 'meta.json')));
const buf = fs.readFileSync(glb); const ab = buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
const gltf = await new Promise((res, rej) => new GLTFLoader().parse(ab, '', res, rej));
const meshes = []; gltf.scene.traverse(o => { if (o.isSkinnedMesh) meshes.push(o); });
console.log(`three.js loaded ${glb}: ${meshes.length} skinned primitives, animations [${gltf.animations.map(a => a.name + ' ' + a.duration.toFixed(2) + 's').join(', ')}]`);
const mixer = new THREE.AnimationMixer(gltf.scene); let worst = 0, ok = true; const v = new THREE.Vector3();
for (const [name, list] of Object.entries(meta.anims)) {
  const clip = gltf.animations.find(a => a.name === name); if (!clip) { console.log(`  MISSING animation ${name}`); ok = false; continue; }
  mixer.stopAllAction(); const act = mixer.clipAction(clip); act.play(); let w = 0;
  for (const e of list) {
    mixer.setTime(e.t); gltf.scene.updateMatrixWorld(true); const exp = new Float32Array(fs.readFileSync(path.join(dump, e.file)).buffer.slice(0));
    let n = 0, err = 0; for (const m of meshes) { m.skeleton.update(); const cnt = m.geometry.attributes.position.count;
      for (let i = 0; i < cnt; i++) { m.getVertexPosition(i, v); v.applyMatrix4(m.matrixWorld);
        const d = Math.hypot(v.x - exp[3*n], v.y - exp[3*n+1], v.z - exp[3*n+2]); if (d > err) err = d; n++; } }
    if (n !== e.n) { console.log(`  vertex count mismatch ${n} vs ${e.n}`); ok = false } w = Math.max(w, err);
  }
  console.log(`  animation '${name}': ${list.length} times, max |three.js skinned - generator| = ${w.toExponential(2)} m`); worst = Math.max(worst, w);
}
ok = ok && worst < 1e-4; console.log(`THREE.JS COMPARE ${ok ? 'PASS' : 'FAIL'} (worst ${worst.toExponential(2)} m; tolerance 1e-4 = float32 position rounding + three.js matrix math)`);
process.exit(ok ? 0 : 1);
