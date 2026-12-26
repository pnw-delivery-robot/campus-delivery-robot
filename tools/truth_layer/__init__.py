"""The truth layer: the campus at 1:1 for Unity, made from what tools/gen_campus.py writes.

`tools/unity_export.py` is the command. The steps, in order (export.py):
  sdf.py -> landscape.py (ground, trees, furniture) -> buildings.py (shells, doors) -> ground_cut.py -> panels.py (fronts)
  -> scene.py (the .glb), manifest.py (campus_manifest.json), cart.py (cart.json)
geometry.py, soup.py, shells.py, doors.py and gltf.py are the parts they are built from; none of those reads or writes the scene.
"""
