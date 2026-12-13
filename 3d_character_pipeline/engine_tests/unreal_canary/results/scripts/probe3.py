import unreal
im = unreal.InterchangeManager.get_interchange_manager_scripted()
print("PROBE IM:", im)
print("PROBE formats glb/gltf:", [f for f in im.get_supported_formats(unreal.InterchangeSourceAssetType.NONE if hasattr(unreal,"InterchangeSourceAssetType") else None) if "gl" in f.lower()] if False else "see next")
try:
    fm = im.get_supported_formats(unreal.InterchangeTranslatorType.ASSETS)
    print("PROBE assets formats gl*:", [f for f in fm if "gl" in str(f).lower()])
    fm2 = im.get_supported_formats(unreal.InterchangeTranslatorType.SCENES)
    print("PROBE scenes formats gl*:", [f for f in fm2 if "gl" in str(f).lower()])
except Exception as e:
    print("PROBE formats err:", e)
print("PROBE import_asset doc:", im.import_asset.__doc__)
print("PROBE create_source_data doc:", im.create_source_data.__doc__)
print("PROBE ImportAssetParameters:", [m for m in dir(unreal.ImportAssetParameters) if not m.startswith("_")] if hasattr(unreal,"ImportAssetParameters") else "missing")
print("PROBE pipelines:", [c for c in dir(unreal) if "Pipeline" in c and "Interchange" in c])
print("PROBE AnimLib:", [m for m in dir(unreal.AnimationLibrary) if "bone" in m.lower() or "track" in m.lower() or "frame" in m.lower() or "pose" in m.lower()])
