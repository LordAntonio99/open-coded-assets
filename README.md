# Open Coded Assets

Free 3D models for games, built with code and textured with PBR maps. Turn them in the browser at
https://lordantonio99.github.io/open-coded-assets/ and download each one from
[Releases](https://github.com/LordAntonio99/open-coded-assets/releases/latest).

Each ZIP holds the rigged FBX (only the guns and the medkit have bones; the butterfly knife comes as four parts that turn on their own origins), the full-size maps and a light, static GLB for a quick look (the page may use a smaller one).
Units are real-world. Map names include the FBX material they belong to. On the PDW 5.7 mm, make `Smoke` and `Glass`
see-through (about 60% and 25% opacity). On the hospital beds, `Estructura` is the frame, `Tela` the linen (make it
two-sided) and `Suero` the drip, whose BaseColor carries opacity in its alpha. `Cama_Trama_NormalDX` is a weave to tile
over the linen, about every 32 mm. On the iron lung, `Vidrio` is the glass, with opacity in its BaseColor alpha, and
`Sabana` the linen (two-sided, same weave). On the antique wheelchair, `Rejilla` is
the cane, cut out by its BaseColor alpha (masked, two-sided). On the straitjackets, `Lona` is the canvas (two-sided). On the plants, `Hojas` is the leaves and petals, cut out the same way;
all seven plants share that leaf atlas. On the pocket watch, `Vidrio` is the crystal, also with opacity in its alpha. The antique incubator has the same kind of `Vidrio`, and so do the plastic sheets of the decontamination shower and the zip door, and the broken panes of the phone booth.
In the medkit, turn the `Tapa` bone about the hinge to open the lid (up to 180°) and slide `Cursor1` and `Cursor2` back along
the zip; `SM_Botiquin` is the closed pouch alone, for dropping in a level. The `UCX_` boxes in the furniture and container FBX are collision for Unreal.
Maps are BaseColor (sRGB), NormalDX (DirectX, flip green for Blender or Godot) and ORM (occlusion, roughness, metallic; linear).

## Licence

Models and textures: [CC BY 4.0](LICENSE). Credit "Open Coded Assets". The katana textures start from CC0 photographs by
[Poly Haven](https://polyhaven.com). The bodies of the
crucifixes and the saint, the head and hand in the specimen cabinet, the head and hands of the porcelain doll, the gloves of the hazmat suit and the biohazard drums, the broken angel, and the hand in the fresh grave, start from the CC0 base mesh of [MakeHuman](http://www.makehumancommunity.org). `vendor/` keeps its own licences.

Real-world designs are reproduced as game props; no manufacturer made or endorses them. These are surface models, not
printable or working parts. The models were built with Python scripts written with AI assistance.

## Add a model

1. `python tools/build_web.py <slug> <file.fbx> <texture prefix>` (needs bpy 4.4 and Pillow).
2. Add the entry to `models.json` with the numbers it prints, then run `python tools/check.py`.
   `--turn` and `--pose` turn or open the model for the page only.
3. Upload `dist/<slug>.zip` to a release.
