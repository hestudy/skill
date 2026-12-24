"""Shot-range off-camera geometry auditor and pruner for cinema-craft.

Prevents multi-part `.blend` snowball bloat (e.g., 1 GB+ files with tens of thousands of
unseen historical leaves slowing down EEVEE and Cycles scene loading) by testing every
renderable MESH object's world AABB against the padded camera frustum across [start, end].

Modes:
  - Audit only (default): writes JSON report of visible vs cullable objects & polygon savings.
  - --apply             : hides cullable objects (hide_render=True, hide_viewport=True)
                          and saves to --out-blend (never overwrites source .blend unless
                          --out-blend matches input).
  - --purge             : removes cullable objects and purges orphan mesh datablocks into
                          --out-blend for maximum file-size reduction on shot-only scenes.

Always protect shadow-casting canopies, sky backdrops, and indirect bounce meshes via
--keep-prefix / --keep-collection, and verify the join frame before final Master rendering!

Usage:
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup scene_part4.blend \
      --python-exit-code 1 -P scaffold/frustum_cull.py -- \
      --start 721 --end 960 --step 2 --margin 0.25 \
      --keep-prefix Sun --keep-prefix Sky --keep-prefix Canopy \
      --out logs/cull_report.json
"""
import argparse
import json
import math
import sys
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np


def aabb_corners(aabb_min: Sequence[float], aabb_max: Sequence[float]) -> np.ndarray:
    x0, y0, z0 = float(aabb_min[0]), float(aabb_min[1]), float(aabb_min[2])
    x1, y1, z1 = float(aabb_max[0]), float(aabb_max[1]), float(aabb_max[2])
    return np.array(
        [
            [x0, y0, z0], [x1, y0, z0], [x0, y1, z0], [x1, y1, z0],
            [x0, y0, z1], [x1, y0, z1], [x0, y1, z1], [x1, y1, z1],
        ],
        dtype=np.float64,
    )


def aabb_visible_in_frustum(
    aabb_min: Sequence[float],
    aabb_max: Sequence[float],
    cam_pos: Sequence[float],
    right: Sequence[float],
    up: Sequence[float],
    fwd: Sequence[float],
    half_tan_x: float,
    half_tan_y: float,
    near: float = 0.004,
    far: float = 1000.0,
    margin: float = 0.25,
) -> bool:
    """Conservative AABB-vs-frustum test in camera coordinates with angular padding `margin`.

    `margin=0.25` pads horizontal/vertical half-tangents by +25% so motion blur, grazing
    silhouettes, and nearby shadow casters are never accidentally culled.
    """
    corners = aabb_corners(aabb_min, aabb_max)
    rel = corners - np.asarray(cam_pos, dtype=np.float64)[None, :]
    r = np.asarray(right, dtype=np.float64)
    u = np.asarray(up, dtype=np.float64)
    f = np.asarray(fwd, dtype=np.float64)

    z = rel @ f
    if np.all(z < near) or np.all(z > far):
        return False

    x = rel @ r
    y = rel @ u
    # Clamp positive depth for plane tests so AABBs straddling the near plane stay conservative
    z_pos = np.maximum(z, near)
    tx = half_tan_x * (1.0 + max(0.0, float(margin)))
    ty = half_tan_y * (1.0 + max(0.0, float(margin)))

    # Separating-axis check against the 4 padded side frustum planes
    if np.all(x > z_pos * tx) or np.all(x < -z_pos * tx):
        return False
    if np.all(y > z_pos * ty) or np.all(y < -z_pos * ty):
        return False
    return True


def summarize_cull_candidates(
    objects_meta: Sequence[dict],
    visible_names: Iterable[str],
    keep_prefixes: Sequence[str] = (),
    keep_collections: Sequence[str] = (),
) -> dict:
    """Partition mesh objects into kept (visible or protected) vs cullable candidates."""
    vis = set(visible_names)
    prefixes = tuple(p for p in keep_prefixes if p)
    cols = set(c for c in keep_collections if c)

    kept_visible = []
    kept_protected = []
    cullable = []

    for meta in objects_meta:
        name = meta["name"]
        obj_cols = set(meta.get("collections", []))
        if name in vis:
            kept_visible.append(meta)
        elif (prefixes and name.startswith(prefixes)) or (cols and (obj_cols & cols)):
            kept_protected.append(meta)
        else:
            cullable.append(meta)

    cullable.sort(key=lambda m: int(m.get("polygons", 0)), reverse=True)
    total_polys = sum(int(m.get("polygons", 0)) for m in objects_meta)
    cull_polys = sum(int(m.get("polygons", 0)) for m in cullable)

    return {
        "total_meshes": len(objects_meta),
        "visible_meshes": len(kept_visible),
        "protected_meshes": len(kept_protected),
        "cullable_meshes": len(cullable),
        "total_polygons": total_polys,
        "cullable_polygons": cull_polys,
        "polygon_reduction_pct": round(100.0 * cull_polys / total_polys, 2) if total_polys else 0.0,
        "cullable_names": [m["name"] for m in cullable],
        "top_cullable": [
            {"name": m["name"], "polygons": int(m.get("polygons", 0))}
            for m in cullable[:20]
        ],
    }


def parse_args(argv=None):
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--start", type=int, required=True)
    p.add_argument("--end", type=int, required=True)
    p.add_argument("--step", type=int, default=2, help="Frame sampling stride across [start, end]")
    p.add_argument("--margin", type=float, default=0.25, help="Frustum angular padding fraction (default 0.25)")
    p.add_argument("--keep-prefix", action="append", default=[], help="Object name prefix to protect")
    p.add_argument("--keep-collection", action="append", default=[], help="Collection name to protect")
    p.add_argument("--apply", action="store_true", help="Hide cullable objects in viewport and render")
    p.add_argument("--purge", action="store_true", help="Unlink cullable objects and purge orphan meshes")
    p.add_argument("--out", default="logs/cull_report.json")
    p.add_argument("--out-blend", default="", help="Output .blend path when using --apply or --purge")
    return p.parse_args(argv)


def run_blender_cull(scene, opt) -> dict:
    import bpy
    from mathutils import Vector

    cam = scene.camera
    if cam is None:
        raise RuntimeError("No active camera found in scene")

    candidates = [
        o for o in scene.objects
        if o.type == "MESH" and not o.hide_render
    ]
    objects_meta = [
        {
            "name": o.name,
            "polygons": len(o.data.polygons) if o.data else 0,
            "collections": [c.name for c in o.users_collection],
        }
        for o in candidates
    ]

    aspect = (
        float(scene.render.resolution_x) * float(scene.render.pixel_aspect_x)
        / max(1.0, float(scene.render.resolution_y) * float(scene.render.pixel_aspect_y))
    )
    visible_names: set[str] = set()
    frames = list(range(opt.start, opt.end + 1, max(1, opt.step)))
    if frames[-1] != opt.end:
        frames.append(opt.end)

    for f in frames:
        scene.frame_set(f)
        deps = bpy.context.evaluated_depsgraph_get()
        c_eval = cam.evaluated_get(deps)
        mw = c_eval.matrix_world
        cam_pos = np.array(mw.translation, dtype=np.float64)
        rot = mw.to_3x3()
        right = np.array(rot @ Vector((1.0, 0.0, 0.0)), dtype=np.float64)
        up = np.array(rot @ Vector((0.0, 1.0, 0.0)), dtype=np.float64)
        fwd = np.array(rot @ Vector((0.0, 0.0, -1.0)), dtype=np.float64)
        right /= max(1e-12, float(np.linalg.norm(right)))
        up /= max(1e-12, float(np.linalg.norm(up)))
        fwd /= max(1e-12, float(np.linalg.norm(fwd)))

        cam_data = c_eval.data
        angle_x = float(cam_data.angle_x)
        angle_y = float(cam_data.angle_y) if hasattr(cam_data, "angle_y") else 2.0 * math.atan(math.tan(angle_x / 2.0) / aspect)
        half_tan_x = math.tan(angle_x / 2.0)
        half_tan_y = math.tan(angle_y / 2.0)
        near = float(cam_data.clip_start)
        far = float(cam_data.clip_end)

        for o in candidates:
            if o.name in visible_names:
                continue
            oe = o.evaluated_get(deps)
            if not oe.bound_box:
                continue
            world_pts = [oe.matrix_world @ Vector(corner) for corner in oe.bound_box]
            xs = [p.x for p in world_pts]
            ys = [p.y for p in world_pts]
            zs = [p.z for p in world_pts]
            if aabb_visible_in_frustum(
                (min(xs), min(ys), min(zs)),
                (max(xs), max(ys), max(zs)),
                cam_pos, right, up, fwd,
                half_tan_x, half_tan_y,
                near=near, far=far, margin=opt.margin,
            ):
                visible_names.add(o.name)

    report = summarize_cull_candidates(
        objects_meta,
        visible_names,
        keep_prefixes=opt.keep_prefix,
        keep_collections=opt.keep_collection,
    )
    report["range"] = [opt.start, opt.end]
    report["sampled_frames"] = len(frames)
    report["margin"] = opt.margin
    report["applied"] = bool(opt.apply or opt.purge)
    report["purged"] = bool(opt.purge)

    if opt.apply or opt.purge:
        cull_set = set(report["cullable_names"])
        for o in list(candidates):
            if o.name not in cull_set:
                continue
            if opt.purge:
                bpy.data.objects.remove(o, do_unlink=True)
            else:
                o.hide_render = True
                o.hide_viewport = True
        if opt.purge:
            for _ in range(3):
                bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
        if opt.out_blend:
            out_blend = Path(opt.out_blend).resolve()
            out_blend.parent.mkdir(parents=True, exist_ok=True)
            bpy.ops.wm.save_as_mainfile(filepath=str(out_blend), compress=True)
            report["out_blend"] = str(out_blend)

    out_path = Path(opt.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main():
    import bpy

    opt = parse_args()
    report = run_blender_cull(bpy.context.scene, opt)
    print(json.dumps({k: v for k, v in report.items() if k != "cullable_names"}, indent=2), flush=True)


if __name__ == "__main__":
    main()
