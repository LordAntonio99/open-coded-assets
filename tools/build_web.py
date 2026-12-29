"""FBX + PNG/JPG maps -> models/<slug>.glb, models/<slug>.webp (to-scale side view) and dist/<slug>.zip.

Prints the measured numbers to copy into models.json; tools/check.py compares them.

python tools/build_web.py <slug> <fbx> <texture prefix> [max texture size] [extra file for the ZIP...]
Needs bpy 4.4, Pillow. Maps are <prefix><Material>_{BaseColor,NormalDX,ORM}; a material with only a BaseColor
is clear plastic, with its opacity in the alpha channel. With all three maps, that alpha cuts holes (cane, mesh).

The page shows the model from -Y. These change only the GLB and the picture, never the FBX in the ZIP:
--turn=x,y,z                      degrees, for models that face another way or lie flat
--pose=bone:x,y,z[:dx,dy,dz]      degrees and millimetres on the world axes; repeat it for each bone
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
from mathutils import Euler, Matrix, Vector

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parents[1]
args = [a for a in sys.argv[1:] if not a.startswith("--")]
options = [a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--")]
assert {k for k, _ in options} <= {"turn", "pose"}, options
slug, fbx, prefix = args[:3]
limit = int(args[3]) if len(args) > 3 else 4096
prefix = Path(prefix)
ALPHA = {"Glass": 0.25, "Smoke": 0.6}  # see-through materials; the rest are opaque

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)



def numbers(text):
    return [float(v) for v in text.split(",")]


def rotation(text):
    return Euler([math.radians(v) for v in numbers(text)]).to_matrix().to_4x4()


for value in (v for k, v in options if k == "pose"):
    name, angles, *move = value.split(":")
    rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    bone = rig.pose.bones[name]
    world = rig.matrix_world @ bone.matrix
    move = Vector(numbers(move[0])) / 1000 if move else Vector()
    pivot = world.translation
    bone.matrix = rig.matrix_world.inverted() @ (
        Matrix.Translation(pivot + move) @ rotation(angles) @ Matrix.Translation(-pivot) @ world)
    bpy.context.view_layer.update()

meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("UCX_")]
turn = rotation(dict(options).get("turn", "0,0,0"))
for o in meshes:  # the viewer never moves the bones, so the skeleton is only weight
    if any(k == "pose" for k, _ in options):
        bpy.context.view_layer.objects.active = o
        for m in [m.name for m in o.modifiers if m.type == "ARMATURE"]:
            bpy.ops.object.modifier_apply(modifier=m)
    world = turn @ o.matrix_world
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
sources = [Path(fbx), *map(Path, args[4:])]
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
            image = Image.open(hits[0])
            if kind == "BaseColor":
                cutout = not plastic and image.mode == "RGBA" and image.getextrema()[3][0] < 128
            image = image.convert("RGBA" if plastic or (cutout and kind == "BaseColor") else "RGB")
            largest = max(largest, *image.size)
            side = limit // 2 if kind == "ORM" and limit > 2048 else limit  # GitHub Pages stops at 1 GB
            image.thumbnail((side, side), Image.LANCZOS)
            if kind == "NormalDX":  # glTF wants OpenGL normals
                r, g, b = image.split()
                image = Image.merge("RGB", (r, ImageOps.invert(g), b))
            if kind == "BaseColor":
                out = Path(tmp) / f"{name}_{kind}.webp"
                image.save(out, quality=84)
            else:  # data maps need 4:4:4, which lossy WebP lacks
                out = Path(tmp) / f"{name}_{kind}.jpg"
                image.save(out, quality=82, subsampling=0, optimize=True, progressive=True)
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
        if cutout:  # the exporter reads a rounded alpha as a mask cut at 0.5
            edge = add("ShaderNodeMath")
            edge.operation = "ROUND"
            link(tex["BaseColor"].outputs[1], edge.inputs[0])
            link(edge.outputs[0], shader.inputs["Alpha"])
        if name in ALPHA:
            shader.inputs["Alpha"].default_value = ALPHA[name]
            mat.surface_render_method = "BLENDED"

    points = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]  # bound_box grows when turned
    size = [max(p[i] for p in points) - min(p[i] for p in points) for i in range(3)]
    for o in meshes:
        o.data.calc_loop_triangles()
    triangles = sum(len(o.data.loop_triangles) for o in meshes)

    # Height of the model at mid-length: the centre of a rifle's bounds is empty air under the barrel.
    middle = (max(p[0] for p in points) + min(p[0] for p in points)) / 2
    aim = statistics.median([p[2] for p in points if abs(p[0] - middle) < size[0] * .02] or [p[2] for p in points])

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
    scene.render.resolution_x, scene.render.resolution_y = (round(1400 * v / max(size[0], size[2])) for v in (size[0], size[2]))
    scene.render.filepath = str(Path(tmp) / "side.png")
    bpy.ops.render.render(write_still=True)
    Image.open(scene.render.filepath).save(target.with_suffix(".webp"), quality=86)

assert 0.01 < max(size) < 5, f"{slug}: odd scale, {size} m"

package = ROOT / "dist" / f"{slug}.zip"
package.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(package, "w") as z:  # maps are already compressed
    for path in sources + [target, ROOT / "LICENSE", ROOT / "README.md"]:
        z.write(path, f"{slug}/{path.name}")

print("STATS", slug, json.dumps({
    "triangles": triangles, "size_mm": [round(v * 1000) for v in size], "materials": len(used), "aim_m": round(aim, 3),
    "texture": largest, "web_mb": round(target.stat().st_size / 1e6, 1),
    "zip_mb": round(package.stat().st_size / 1e6)}))
