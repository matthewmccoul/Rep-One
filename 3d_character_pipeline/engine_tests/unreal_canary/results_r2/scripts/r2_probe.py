import unreal, os
out = []
def grab(cls, words):
    names = [n for n in dir(cls) if not n.startswith("_") and any(w in n.lower() for w in words)]
    out.append(f"{cls.__name__}: {names}")
for cls_name in ("SkeletonModifier", "SkeletalMeshComponent", "Skeleton", "SkeletalMesh", "AnimationLibrary", "AnimSequence", "AnimSequenceBase", "PoseableMeshComponent", "SkinnedMeshComponent"):
    c = getattr(unreal, cls_name, None)
    if c is None:
        out.append(f"{cls_name}: NOT PRESENT in unreal module")
    else:
        grab(c, ("bone", "parent", "pose", "ref_skel", "hierarch", "frame", "rate", "length", "num_"))
for extra in ("AnimPoseExtensions", "AnimPose", "AnimPoseEvaluationOptions", "SkeletalMeshEditorSubsystem", "SkeletalMeshEditingLibrary"):
    out.append(f"{extra}: {'present' if hasattr(unreal, extra) else 'absent'}")
open(os.environ["PROBE_OUT"], "w").write("\n".join(out))
unreal.log("R2PROBE_DONE")
