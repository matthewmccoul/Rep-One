# Unreal canary pack (each file: a green ball "Puff" on a small body; one feature each)
Import each .glb with the glTF/Interchange importer (UE newest), default settings first. Note per file: did it import, skeleton bones, animation count/names/lengths, does it move.

| file | expect | what it tests |
|---|---|---|
| c1_one_animation_rotation | 1 skeletal mesh, 1 anim (Idle) | basic skin + rotation |
| c2_three_animations | 3 anim sequences, correct names | several clips in one file |
| c3_scale_channel | the red tip ball pulses bigger/smaller in anim (bone `Tip`) | scale channel imports |
| c4a_hidden_by_scale_keys_unreal_profile | ball tiny/invisible in Idle, grows in Appear | OUR UNREAL DEFAULT for hidden parts (node scale 1, scale keys) |
| c4b_hidden_by_node_scale_gltf_profile | same, but bone has scale 0.001 at bind | tests the micro-scale-joint risk (expected to be the worse one) |
| c5_static_translucent_material | ball 40% see-through | alphaMode BLEND material import |
| c6a_animated_opacity_sidecar_only | mesh+anim only; fade NOT expected in Unreal | fade lives in c6a_..._opacity.json (you'd drive it by a material parameter) |
| c6b_animated_opacity_pointer | does import survive the KHR_animation_pointer channel? does anything fade? | pointer channel (Epic said unsupported) |
| c7_translation_channel_non_root | ball slides 30 cm along Z | translation on a child bone |
| c8_facing_nose_on_plus_z | long red nose on source +Z (glTF front); round 2: which Unreal axis does it point along? | facing needs a rotation at import |

Also note: facing direction after import, scale (should be ~metres->cm), and whether any file creates extra 1-frame/1-second sequences or splits the mesh.
