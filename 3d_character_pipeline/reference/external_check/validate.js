// usage: node validate.js file.glb ...   -> prints the Khronos glTF-Validator summary for each file
const fs = require('fs'); const validator = require('gltf-validator');
(async () => {
  for (const f of process.argv.slice(2)) {
    const asset = new Uint8Array(fs.readFileSync(f));
    const r = await validator.validateBytes(asset, {uri: f, maxIssues: 50});
    const i = r.issues; console.log(`${f}\n  validator ${r.validatorVersion}: errors ${i.numErrors}, warnings ${i.numWarnings}, infos ${i.numInfos}, hints ${i.numHints}`);
    for (const m of i.messages.slice(0, 12)) console.log(`   [${['ERR','WARN','INFO','HINT'][m.severity]}] ${m.code}: ${m.message} @ ${m.pointer}`);
    const inf = r.info; console.log(`  info: animations ${inf.animationCount}, materials ${inf.materialCount}, vertices ${inf.totalVertexCount}, triangles ${inf.totalTriangleCount}`);
  }
})();
