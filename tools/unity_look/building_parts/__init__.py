"""The parts of the buildings layer (tools/unity_look/buildings.py is the command and calls layer.py).

Facts, one place each:   styles.py (what each building looks like), defaults.py (sizes chosen here), notes.py (reads worlds_src/)
What goes where:         plans.py (the truth layer's outlines), walls.py, style.py, door_words.py -> door_places.py, windows.py
Triangles:               wall_meshes.py, window_meshes.py, door_meshes.py, slabs.py, made of mesh.py and materials.py
Together and written:    site.py (all buildings), layer.py (the steps), gltf.py and writer.py (.glb), manifest.py
To change how a building looks, edit its entry in styles.py; nothing else names a building, except the aliases in door_words.py.
"""
