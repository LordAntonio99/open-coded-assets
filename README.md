# Open Coded Assets

Free 3D models for games, built with code and textured with PBR maps. Turn them in the browser at
https://lordantonio99.github.io/open-coded-assets/ and download each one from
[Releases](https://github.com/LordAntonio99/open-coded-assets/releases/latest).

Each ZIP holds the rigged FBX (the katana and the knives have no bones; the butterfly knife comes as four parts that turn on their own origins), the full-size maps and the light, static GLB used on the page.
Units are real-world. Map names include the FBX material they belong to. On the PDW 5.7 mm, make `Smoke` and `Glass`
see-through (about 60% and 25% opacity).
Maps are BaseColor (sRGB), NormalDX (DirectX, flip green for Blender or Godot) and ORM (occlusion, roughness, metallic; linear).

## Licence

Models and textures: [CC BY 4.0](LICENSE). Credit "Open Coded Assets". The katana textures start from CC0 photographs by
[Poly Haven](https://polyhaven.com). `vendor/` keeps its own licences.

Real-world designs are reproduced as game props; no manufacturer made or endorses them. These are surface models, not
printable or working parts. The models were built with Python scripts written with AI assistance.

## Add a model

1. `python tools/build_web.py <slug> <file.fbx> <texture prefix>` (needs bpy 4.4 and Pillow).
2. Add the entry to `models.json` with the numbers it prints, then run `python tools/check.py`.
3. Upload `dist/<slug>.zip` to a release.
