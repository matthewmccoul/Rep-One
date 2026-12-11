# external_check — independent checks of an exported .glb
`verify_glb.py` uses our own math, so it can share our mistakes. These two do not:
```bash
cd reference/external_check && npm install gltf-validator three     # skip if node_modules/ is already there
node validate.js path/to/model_rigged.glb                       # Khronos glTF-Validator: want errors 0, warnings 0
python3 dump_expected.py character.py OUT_DIR dump_dir [clips_file.py]   # generator's skinned vertices per animation (CLIPS in character.py or clips_file.py); OUT_DIR is unused here. Uses this folder's parent `reference/` as the engine: if your character imports a COPY of it, set PIPELINE_REFERENCE=<that copy>
node compare_three.mjs OUT_DIR/model_rigged.glb dump_dir        # three.js plays every animation; want COMPARE PASS (< 1e-4 m)
```
For animated opacity as `KHR_animation_pointer` channels (write the file with `opacity="both"`; the default is a sidecar JSON, which `verify_glb.py` checks): `python3 dump_alpha.py character.py [clips_file.py|-] alpha.json` then `node compare_alpha_three.mjs model_rigged.glb alpha.json`
(uses the Needle plugin `@needle-tools/three-animation-pointer`, in package.json; plain three.js ignores those channels).
`UNUSED_OBJECT` infos for TEXCOORD_0 are harmless. This is the only independent check available here: nothing has been opened in Unity, Unreal, Godot or Blender.
