import unreal
print("PROBE IM attrs:", [m for m in dir(unreal.InterchangeManager) if not m.startswith("_")])
print("PROBE classes:", sorted([c for c in dir(unreal) if c.startswith("Interchange")]))
print("PROBE AssetImportTask attrs:", [m for m in dir(unreal.AssetImportTask) if not m.startswith("_")])
print("PROBE FbxImportUI:", hasattr(unreal,"FbxImportUI"))
