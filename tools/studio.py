"""Writes studio.hdr, the lighting of the viewer. python tools/studio.py (needs NumPy)"""
from pathlib import Path

import numpy as np

W, H = 256, 128
azimuth = (np.arange(W) + .5) / W * 360
elevation = (90 - (np.arange(H) + .5) / H * 180)[:, None]


def soft(distance, half, edge):
    return np.clip((half + edge - np.abs(distance)) / edge, 0, 1) ** 2 * (3 - 2 * np.clip((half + edge - np.abs(distance)) / edge, 0, 1))


light = np.where(elevation > 0, .75, .45) * np.ones((H, W))  # grey room, so dark metal never mirrors black
light += 5 * soft(elevation - 78, 14, 14)  # overhead softbox
for centre, power in ((30, 5), (120, 3), (210, 5), (300, 3)):  # strips on every side: the camera orbits
    light += power * soft((azimuth - centre + 180) % 360 - 180, 12, 10) * soft(elevation - 22, 24, 12)
rgb = light[..., None] * np.array([1, .985, .96])

mantissa, exponent = np.frexp(rgb.max(-1))
rgbe = np.dstack([rgb * (mantissa * 256 / rgb.max(-1))[..., None], exponent + 128]).astype(np.uint8)
header = f"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y {H} +X {W}\n"
(Path(__file__).resolve().parents[1] / "studio.hdr").write_bytes(header.encode() + rgbe.tobytes())
