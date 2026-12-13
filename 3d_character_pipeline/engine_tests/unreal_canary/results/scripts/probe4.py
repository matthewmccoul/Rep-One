import unreal
print("PROBE Skeleton:", [m for m in dir(unreal.Skeleton) if not m.startswith("_") and any(k in m.lower() for k in ("bone","ref","pose","tree","socket"))])
print("PROBE SkeletalMesh:", [m for m in dir(unreal.SkeletalMesh) if not m.startswith("_") and any(k in m.lower() for k in ("bone","ref","skeleton","pose"))])
print("PROBE SKMLib:", [m for m in dir(unreal) if "SkeletalMesh" in m and ("Library" in m or "Subsystem" in m)])
print("PROBE SkelLib:", [m for m in dir(unreal) if "SkeletonModifier" in m or "SkeletalMeshModifier" in m or "SkeletalMeshEditorSubsystem" in m])
m = unreal.load_asset("/Game/Canary_default/c3_scale_channel/c3_scale_channel/SkeletalMeshes/c3_scale_channel.c3_scale_channel")
sk = m.get_editor_property("skeleton")
for fn in ("get_reference_pose","get_bone_tree","get_bone_names","get_num_bones"):
    print("PROBE sk", fn, hasattr(sk, fn), hasattr(m, fn))
try:
    mod = unreal.SkeletonModifier()
    mod.set_skeletal_mesh(m)
    names = mod.get_all_bone_names()
    print("PROBE SkeletonModifier bones:", [str(n) for n in names])
    for n in names:
        print("PROBE bone", str(n), "parent", str(mod.get_parent_bone_name(n)), "xf", mod.get_bone_transform(n, True))
except Exception as e:
    print("PROBE modifier err:", e)
