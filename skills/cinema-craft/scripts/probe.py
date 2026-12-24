"""Stage 0: Blender 5.x API & Cycles GPU (Apple Metal / CUDA / OPTIX) smoke probe.

Usage:
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --python-exit-code 1 \
      -P scaffold/probe.py -- --out renders/probe/smoke.png
"""
import argparse
import json
import sys
import time
from pathlib import Path
import bpy


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="renders/probe/smoke.png")
    p.add_argument("--device", default="METAL", choices=["METAL", "OPTIX", "CUDA", "HIP", "ONEAPI", "CPU"])
    p.add_argument("--width", type=int, default=320)
    p.add_argument("--samples", type=int, default=16)
    return p.parse_args(argv)


def main():
    opt = parse_args()
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences

    active_devices = []
    if opt.device != "CPU":
        prefs.compute_device_type = opt.device
        prefs.refresh_devices()
        for dev in prefs.devices:
            dev.use = dev.type == opt.device
            if dev.use:
                active_devices.append({"name": dev.name, "type": dev.type})
        if not active_devices:
            raise RuntimeError(f"Requested Cycles compute device '{opt.device}' is unavailable.")
        scene.cycles.device = "GPU"
    else:
        scene.cycles.device = "CPU"
        active_devices.append({"name": "CPU", "type": "CPU"})

    scene.cycles.samples = opt.samples
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.resolution_x = opt.width
    scene.render.resolution_y = round(opt.width * 9 / 16)
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"

    # Verify Blender 5.x compositor_node_group API vs legacy node_tree
    comp_api = "compositing_node_group" if hasattr(scene, "compositing_node_group") else "legacy_node_tree"
    if comp_api == "compositing_node_group":
        ng = bpy.data.node_groups.new("ProbeComp", "CompositorNodeTree")
        scene.compositing_node_group = ng
        ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers")
        glare = ng.nodes.new("CompositorNodeGlare")
        if "Type" in glare.inputs:
            glare.inputs["Type"].default_value = "Fog Glow"
        out_node = ng.nodes.new("NodeGroupOutput")
        ng.links.new(rl.outputs[0], glare.inputs[0])
        ng.links.new(glare.outputs[0], out_node.inputs[0])

    # Probe Principled BSDF socket names for version compatibility
    mat = bpy.data.materials.new("ProbeMat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf_sockets = [i.name for i in bsdf.inputs] if bsdf else []

    out_path = Path(opt.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(out_path)

    timings = []
    for _ in range(2):
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        timings.append(round(time.time() - t0, 3))

    engine_ids = sorted(i.identifier for i in scene.render.bl_rna.properties["engine"].enum_items)
    report = {
        "blender_version": bpy.app.version_string,
        "available_engines": engine_ids,
        "compute_device": opt.device,
        "active_devices": active_devices,
        "compositor_api": comp_api,
        "agx_look": scene.view_settings.look,
        "principled_sockets_count": len(bsdf_sockets),
        "smoke_render_seconds": timings,
        "smoke_image": str(out_path),
    }
    report_path = out_path.parent / "probe_report.json"
    report_path.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
