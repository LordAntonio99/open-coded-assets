"""Compares models.json with the built files. python tools/check.py"""
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
total = 0
for m in json.loads((ROOT / "models.json").read_text("utf8")):
    glb = ROOT / "models" / f"{m['slug']}.glb"
    data = glb.read_bytes()
    total += len(data)
    assert data[:4] == b"glTF" and len(data) < 100e6, glb  # GitHub rejects files over 100 MB
    gltf = json.loads(data[20:20 + struct.unpack("<I", data[12:16])[0]])
    triangles = sum(gltf["accessors"][p["indices"]]["count"] // 3 for mesh in gltf["meshes"] for p in mesh["primitives"]
                    ) if len(gltf["meshes"]) == len([n for n in gltf["nodes"] if "mesh" in n]) else None
    assert triangles == m["triangles"], f"{glb}: {triangles} triangles, models.json says {m['triangles']}"
    assert round(len(data) / 1e6, 1) == m["web_mb"], glb
    assert glb.with_suffix(".webp").exists(), glb
    for private in (b"Users\\", b"/Users/"):
        assert private not in data, f"{glb} holds a local path"
assert total < 1e9, "GitHub Pages sites stop at 1 GB"
print("ok,", round(total / 1e6), "MB of models")
