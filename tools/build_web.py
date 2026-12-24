"""FBX + PNG/JPG maps -> models/<slug>.glb, models/<slug>.webp (to-scale side view) and dist/<slug>.zip.

Prints the measured numbers to copy into models.json; tools/check.py compares them.

python tools/build_web.py <slug> <fbx> <texture prefix> [max texture size] [extra file for the ZIP...]
Needs bpy 4.4, Pillow. Maps are <prefix><Material>_{BaseColor,NormalDX,ORM}; a material with only a BaseColor
is clear plastic, with its opacity in the alpha channel.
"""
import json
import math
import statistics
import sys
import tempfile
import zipfile
from pathlib import Path

import bpy
from PIL import Image, ImageOps
from mathutils import Vector

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parents[1]
slug, fbx, prefix = sys.argv[1:4]
limit = int(sys.argv[4]) if len(sys.argv) > 4 else 4096
prefix = Path(prefix)
ALPHA = {"Glass": 0.25, "Smoke": 0.6}  # see-through materials; the rest are opaque

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)

meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("UCX_")]
for o in meshes:  # the viewer shows the rest pose, so the skeleton is only weight
    world = o.matrix_world.copy()
    o.modifiers.clear()
    o.vertex_groups.clear()
    o.parent = None
    o.matrix_world = world
for o in list(bpy.data.objects):
    if o not in meshes:
        bpy.data.objects.remove(o)

group = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")  # name the exporter looks for
group.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")

largest = 0
sources = [Path(fbx), *map(Path, sys.argv[5:])]
with tempfile.TemporaryDirectory() as tmp:
    used = {s.material for o in meshes for s in o.material_slots if s.material}
    for mat in used:
        name = mat.name.split(".")[0].removeprefix("M_").removeprefix("Cama_").removeprefix(prefix.name)
        maps = {}
        plastic = not list(prefix.parent.glob(f"{prefix.name}{name}_ORM.*"))
        for kind in ("BaseColor",) if plastic else ("BaseColor", "NormalDX", "ORM"):
            hits = [p for p in prefix.parent.glob(f"{prefix.name}{name}_{kind}.*") if p.suffix in (".png", ".jpg")]
            assert len(hits) == 1, f"{slug}: {name} {kind} -> {hits}"
            sources.append(hits[0])
            image = Image.open(hits[0]).convert("RGBA" if plastic else "RGB")
            largest = max(largest, *image.size)
            image.thumbnail((limit, limit), Image.LANCZOS)
            if kind == "NormalDX":  # glTF wants OpenGL normals
                r, g, b = image.split()
                image = Image.merge("RGB", (r, ImageOps.invert(g), b))
            if kind == "BaseColor":
                out = Path(tmp) / f"{name}_{kind}.webp"
                image.save(out, quality=84)
            else:  # data maps need 4:4:4, which lossy WebP lacks
                out = Path(tmp) / f"{name}_{kind}.jpg"
                image.save(out, quality=82, subsampling=0, optimize=True)
            maps[kind] = bpy.data.images.load(str(out))
            if kind != "BaseColor":
                maps[kind].colorspace_settings.name = "Non-Color"
        mat.use_nodes = True
        tree = mat.node_tree
        tree.nodes.clear()
        add, link = tree.nodes.new, tree.links.new
        shader, output = add("ShaderNodeBsdfPrincipled"), add("ShaderNodeOutputMaterial")
        link(shader.outputs[0], output.inputs[0])
        tex = {}
        for kind, image in maps.items():
            tex[kind] = add("ShaderNodeTexImage")
            tex[kind].image = image
        link(tex["BaseColor"].outputs[0], shader.inputs["Base Color"])
        if plastic:
            assert Image.open(sources[-1]).mode == "RGBA", f"{slug}: {name} has no ORM and no alpha"
            link(tex["BaseColor"].outputs[1], shader.inputs["Alpha"])
            shader.inputs["Roughness"].default_value = 0.1
            mat.surface_render_method = "BLENDED"
            continue
        split = add("ShaderNodeSeparateColor")
        link(tex["ORM"].outputs[0], split.inputs[0])
        link(split.outputs[1], shader.inputs["Roughness"])
        link(split.outputs[2], shader.inputs["Metallic"])
        occlusion = add("ShaderNodeGroup")
        occlusion.node_tree = group
        link(split.outputs[0], occlusion.inputs["Occlusion"])
        normal = add("ShaderNodeNormalMap")
        link(tex["NormalDX"].outputs[0], normal.inputs["Color"])
        link(normal.outputs[0], shader.inputs["Normal"])
        if name in ALPHA:
            shader.inputs["Alpha"].default_value = ALPHA[name]
            mat.surface_render_method = "BLENDED"

    points = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    size = [max(p[i] for p in points) - min(p[i] for p in points) for i in range(3)]
    for o in meshes:
        o.data.calc_loop_triangles()
    triangles = sum(len(o.data.loop_triangles) for o in meshes)

    # Height of the model at mid-length: the centre of a rifle's bounds is empty air under the barrel.
    middle = (max(p[0] for p in points) + min(p[0] for p in points)) / 2
    corners = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
    aim = statistics.median(p[2] for p in corners if abs(p[0] - middle) < size[0] * .02)

    target = ROOT / "models" / f"{slug}.glb"
    bpy.ops.export_scene.gltf(filepath=str(target), export_format="GLB", export_image_format="AUTO",
                              export_animations=False, export_skins=False, export_morph=False)

    # Orthographic side view cropped to the bounds, so the page can show every model at one scale.
    centre = [(max(p[i] for p in points) + min(p[i] for p in points)) / 2 for i in range(3)]
    scene = bpy.context.scene
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    camera.data.type, camera.data.ortho_scale = "ORTHO", max(size[0], size[2])
    camera.location = (centre[0], centre[1] - 3, centre[2])
    camera.rotation_euler = (math.pi / 2, 0, 0)
    scene.camera = camera
    scene.collection.objects.link(camera)
    for height, power, angle in ((2, 45, 0.5), (0.4, 14, 1.35)):
        lamp = bpy.data.objects.new("Lamp", bpy.data.lights.new("Lamp", "AREA"))
        lamp.data.energy, lamp.data.size = power, 2
        lamp.location = (centre[0], centre[1] - height * math.tan(angle), centre[2] + height)
        lamp.rotation_euler = (angle, 0, 0)
        scene.collection.objects.link(lamp)
    scene.world = bpy.data.worlds.new("World")
    scene.world.color = (0.5, 0.5, 0.5)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 48
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = 1400
    scene.render.resolution_y = round(1400 * size[2] / size[0])
    scene.render.filepath = str(Path(tmp) / "side.png")
    bpy.ops.render.render(write_still=True)
    Image.open(scene.render.filepath).save(target.with_suffix(".webp"), quality=86)

assert 0.1 < max(size) < 5, f"{slug}: odd scale, {size} m"

package = ROOT / "dist" / f"{slug}.zip"
package.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(package, "w") as z:  # maps are already compressed
    for path in sources + [target, ROOT / "LICENSE", ROOT / "README.md"]:
        z.write(path, f"{slug}/{path.name}")

print("STATS", slug, json.dumps({
    "triangles": triangles, "size_mm": [round(v * 1000) for v in size], "materials": len(used), "aim_m": round(aim, 3),
    "texture": largest, "web_mb": round(target.stat().st_size / 1e6, 1),
    "zip_mb": round(package.stat().st_size / 1e6)}))
