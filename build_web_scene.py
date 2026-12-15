"""Export the original procedural model and lens path for the WebGL viewer."""
import json
import struct
from pathlib import Path

import numpy as np

from christmas_tree_video import (
    CrystallineTreeScene, DURATION, generate_reference_nebula_bg, get_camera_params,
)


def export_scene():
    scene = CrystallineTreeScene(seed=2026)
    blocks = {}
    data = bytearray()

    def add(name, *columns, dtype="<f2"):
        rows = np.column_stack(columns).astype(dtype)
        count, width = rows.shape
        blocks[name] = [len(data), count, width]
        data.extend(rows.tobytes())

    # Attributes are grouped into vec4 slots. Keep lens parameters in float32.
    add("camera", np.array([get_camera_params(t / 120)
                            for t in range(int(DURATION * 120) + 1)]), dtype="<f4")
    sky = generate_reference_nebula_bg()
    add("sky", np.clip(sky[::-1].reshape(-1, 3) * 8192, 0, 255), dtype="u1")
    add("bough", scene.bough_a, scene.bough_h, scene.bough_b, scene.bough_th,
        scene.bough_col, scene.bough_kind)
    # Each bough starts with a group of shadow spines and ends in a rosette.
    spine = scene.bough_kind == 3
    tips = np.flatnonzero(~spine[:-1] & spine[1:])
    tips = tips[(scene.bough_a[tips, 1] > .38) & (scene.bough_h[tips] < .90)][::3]
    add("ornaments", scene.bough_a[tips], scene.bough_h[tips], scene.bough_th[tips])
    for name in ("tree", "flare"):
        add(name, *(getattr(scene, name + "_" + key) for key in
                    ("r", "th", "y", "h", "col", "size" if name == "tree" else "scale", "phase")))
    add("disc", scene.disc_r, scene.disc_th, scene.disc_y, scene.disc_phase,
        scene.disc_col, scene.disc_size)
    add("wave", scene.wv_rmax, scene.wv_th, scene.wv_yjit, scene.wv_phase,
        scene.wv_col, scene.wv_size)
    add("crown", scene.crown_dir, scene.crown_spd, scene.crown_col,
        scene.crown_size, scene.crown_phase, scene.crown_fall_spd)
    add("dust", scene.ast_pts, scene.ast_ring_id, scene.ast_col, scene.ast_size)
    add("core", scene.core_pts, np.ones(len(scene.core_pts)), scene.core_col)
    add("ring", scene.top_ring_pts, scene.top_ring_id, scene.top_ring_col, scene.top_ring_size)
    add("bokeh", scene.bokeh_pts, scene.bokeh_phase, scene.bokeh_col)

    # A small index followed by typed buffers. No rendered animation frames.
    header = json.dumps(blocks).encode("ascii")
    header += b" " * (-len(header) % 4)
    target = Path(__file__).parent / "site" / "scene.bin"
    target.parent.mkdir(exist_ok=True)
    temporary = target.with_suffix(".tmp")
    with temporary.open("wb") as output:
        output.write(struct.pack("<I", len(header)))
        output.write(header)
        output.write(data)
    temporary.replace(target)
    print(f"Exported {len(data):,} bytes to {target.name}")


if __name__ == "__main__":
    export_scene()
