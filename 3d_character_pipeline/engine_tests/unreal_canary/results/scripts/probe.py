import unreal, sys
print("PROBE version:", unreal.SystemLibrary.get_engine_version())
im = unreal.InterchangeManager.get_interchange_manager()
print("PROBE interchange methods:", [m for m in dir(im) if not m.startswith("_")])
print("PROBE import enabled for glb:", im.can_translate_source_data if hasattr(im,"can_translate_source_data") else "n/a")
print("PROBE gltf-ish classes:", [c for c in dir(unreal) if "gltf" in c.lower() or "InterchangeGLTF" in c])
print("PROBE pipeline classes:", [c for c in dir(unreal) if "InterchangeGenericAssetsPipeline" in c or "InterchangeGenericAnimation" in c or "InterchangeGenericMesh" in c or "InterchangeGenericMaterial" in c])
