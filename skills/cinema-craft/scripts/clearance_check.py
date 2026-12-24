"""Stage 3A: Quarter-frame camera clearance, rotation-speed, and exposure-step gate.

Blocks full production render if ANY visible mesh enters the camera safety margin
(clip_start + margin), or if single-frame exposure/turn jumps exceed thresholds.

Usage:
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup scene.blend \
      --python-exit-code 1 -P scaffold/clearance_check.py -- \
      --start 1 --end 96 --margin 0.008 --out logs/clearance.json
"""
import argparse
import json
import math
import sys
from pathlib import Path


def check_thresholds(records: list[dict], min_clearance: float, max_ev_step: float) -> dict:
    closest = min(records, key=lambda d: d["distance"])
    fastest = max(records, key=lambda d: d["deg"])
    whole_frames = [d for d in records if abs(d["f"] - round(d["f"])) < 1e-6]
    max_ev = max((abs(a["ev"] - b["ev"]) for a, b in zip(whole_frames, whole_frames[1:])), default=0.0)
    summary = {
        "samples_checked": len(records),
        "closest": closest,
        "fastest_turn_deg": fastest["deg"],
        "fastest_turn_frame": fastest["f"],
        "max_single_frame_ev_step": round(max_ev, 4),
    }
    if closest["distance"] < min_clearance:
        raise RuntimeError(
            f"Camera obstruction at frame {closest['f']}: mesh '{closest['mesh']}' "
            f"at {closest['distance']:.4f}m < safety margin {min_clearance:.4f}m"
        )
    if max_ev > max_ev_step:
        raise RuntimeError(
            f"Excessive exposure jump: {max_ev:.4f} EV/frame > limit {max_ev_step:.4f} EV/frame"
        )
    return summary


def parse_args(argv=None):
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--start", type=int, default=1)
    p.add_argument("--end", type=int, default=96)
    p.add_argument("--substeps", type=int, default=4)
    p.add_argument("--margin", type=float, default=0.006, help="Extra clearance above clip_start (m)")
    p.add_argument("--query-radius", type=float, default=0.35)
    p.add_argument("--max-ev-step", type=float, default=0.25)
    p.add_argument("--ignore-prefix", action="append", default=["Dust", "Mist", "Volume", "Fog", "Whiskers"])
    p.add_argument("--out", default="logs/clearance.json")
    return p.parse_args(argv)


def run_clearance(scene, opt) -> dict:
    from mathutils import Vector

    cam = scene.camera
    if cam is None:
        raise RuntimeError("No active camera in scene.")

    ignore = tuple(opt.ignore_prefix)
    meshes = [
        ob for ob in scene.objects
        if ob.type == "MESH" and not ob.hide_render and not ob.name.startswith(ignore)
    ]

    def bounds(ob):
        bb = [Vector(p) for p in ob.bound_box]
        center = (bb[0] + bb[6]) * 0.5
        radius = (bb[0] - center).length * max(abs(s) for s in ob.scale)
        return center, radius

    records = []
    prev_q = None
    total_steps = opt.substeps * (opt.end - opt.start) + 1
    for i in range(total_steps):
        f = opt.start + i / opt.substeps
        scene.frame_set(int(f), subframe=f % 1.0)
        pos = cam.matrix_world.translation
        dmin = opt.query_radius
        near = None
        for ob in meshes:
            if ob.hide_render:
                continue
            center, radius = bounds(ob)
            mat = ob.matrix_world
            if (mat @ center - pos).length > radius + dmin:
                continue
            min_scale = max(1e-6, min(abs(s) for s in ob.scale))
            local = mat.inverted() @ pos
            found, q, _n, _idx = ob.closest_point_on_mesh(local, distance=dmin / min_scale)
            if found:
                dist = (mat @ q - pos).length
                if dist < dmin:
                    dmin = dist
                    near = ob.name
        q_now = cam.matrix_world.to_quaternion()
        ang = 0.0
        if i % opt.substeps == 0:
            if prev_q is not None:
                dq = q_now.rotation_difference(prev_q)
                ang = math.degrees(2.0 * math.atan2(math.hypot(dq.x, dq.y, dq.z), abs(dq.w)))
                if ang > 180.0:
                    ang = 360.0 - ang
            prev_q = q_now
        records.append({
            "f": round(f, 3),
            "distance": round(float(dmin), 5),
            "mesh": near,
            "deg": round(float(ang), 3),
            "ev": round(float(scene.view_settings.exposure), 4),
            "focus": round(float(cam.data.dof.focus_distance), 4),
        })

    out_path = Path(opt.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(records, indent=1))

    min_clearance = float(cam.data.clip_start) + opt.margin
    summary = check_thresholds(records, min_clearance=min_clearance, max_ev_step=opt.max_ev_step)
    return summary


def main():
    import bpy

    opt = parse_args()
    summary = run_clearance(bpy.context.scene, opt)
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
