"""Headless 3D interactive preview exporter for remote workflows (zero Blender GUI needed).

Exports:
  1. Lightweight GLB of visible scene geometry (skipping volumetric/particle helpers).
  2. Per-frame camera trajectory & object bounding boxes in JSON (converted to Y-up).
  3. Self-contained interactive HTML viewer with:
     - Camera View (scrub exact animated film camera) & Free Orbit 3D View (inspect blocking/clipping)
     - Play/Pause, timeline scrubber, FPS readout, and animated camera frustum gizmo
     - Built-in zero-dependency 3D wireframe/solid-box Canvas fallback if CDN/WebGL is offline,
       plus full Three.js GLB viewer when network/WebGL is available.

Usage:
  /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup scene.blend \
      --python-exit-code 1 -P scaffold/export_web_preview.py -- \
      --start 1 --end 96 --fps 24 --out output/web_preview.html --embed-glb
"""
import argparse
import base64
import json
import math
import sys
import tempfile
import time
from pathlib import Path

IGNORE_PREFIXES = ("Dust", "Mist", "Volume", "Fog", "Whiskers")


def blender_pos_to_yup(v) -> list[float]:
    """Convert Blender Z-up right-handed (x, y, z) to glTF/Three.js Y-up (x, z, -y)."""
    return [round(float(v[0]), 5), round(float(v[2]), 5), round(float(-v[1]), 5)]


def blender_cam_basis_to_yup(mat_world) -> dict:
    """Extract camera position, forward, up, and right vectors in Y-up coordinates."""
    from mathutils import Vector

    pos = mat_world.translation
    rot = mat_world.to_3x3()
    # In Blender local camera space: +X right, +Y up, -Z forward
    right = (rot @ Vector((1.0, 0.0, 0.0))).normalized()
    up = (rot @ Vector((0.0, 1.0, 0.0))).normalized()
    fwd = (rot @ Vector((0.0, 0.0, -1.0))).normalized()
    return {
        "pos": blender_pos_to_yup(pos),
        "right": blender_pos_to_yup(right),
        "up": blender_pos_to_yup(up),
        "fwd": blender_pos_to_yup(fwd),
    }


def build_html(payload: dict, glb_b64: str | None, glb_rel_path: str | None) -> str:
    data_json = json.dumps(payload, separators=(",", ":"))
    glb_src = f"data:model/gltf-binary;base64,{glb_b64}" if glb_b64 else (glb_rel_path or "")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>Cinema Craft — Headless 3D Interactive Preview</title>
<style>
  * {{ box-sizing: border-box; }}
  html, body {{ margin: 0; height: 100%; background: #101216; color: #eceff4; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; overflow: hidden; }}
  #app {{ display: flex; flex-direction: column; height: 100%; }}
  #topbar {{ display: flex; align-items: center; gap: 10px; padding: 8px 14px; background: #181c22; border-bottom: 1px solid #2b313c; font-size: 13px; flex-wrap: wrap; }}
  #stage {{ position: relative; flex: 1; min-height: 0; }}
  canvas {{ display: block; width: 100%; height: 100%; }}
  #hud {{ position: absolute; top: 10px; left: 12px; background: rgba(16,18,22,0.78); padding: 6px 10px; border-radius: 6px; font-size: 12px; line-height: 1.5; pointer-events: none; border: 1px solid rgba(255,255,255,0.08); }}
  #controls {{ display: flex; align-items: center; gap: 10px; padding: 10px 14px; background: #181c22; border-top: 1px solid #2b313c; }}
  button {{ background: #2a3140; color: #eceff4; border: 1px solid #3c465a; border-radius: 6px; padding: 5px 11px; cursor: pointer; font-size: 12px; }}
  button.active {{ background: #d48c46; color: #111; border-color: #eab071; font-weight: 600; }}
  input[type="range"] {{ flex: 1; accent-color: #d48c46; }}
  .pill {{ padding: 2px 8px; border-radius: 999px; background: #252b36; color: #c7d0dd; font-size: 11px; }}
</style>
</head>
<body>
<div id="app">
  <div id="topbar">
    <strong>Cinema Craft 3D Preview</strong>
    <button id="btnCam" class="active">Film Camera</button>
    <button id="btnOrbit">Free Orbit (Drag / Wheel)</button>
    <span class="pill" id="rendererTag">Initializing...</span>
    <span class="pill" id="metaTag"></span>
  </div>
  <div id="stage">
    <canvas id="fallbackCanvas"></canvas>
    <div id="hud"></div>
  </div>
  <div id="controls">
    <button id="btnPlay">Play</button>
    <input id="scrubber" type="range" min="0" max="0" value="0" />
    <span id="frameLabel" style="min-width:120px;text-align:right;font-variant-numeric:tabular-nums;">F0001</span>
  </div>
</div>

<script>
const PREVIEW = {data_json};
const GLB_URL = {json.dumps(glb_src)};

const frames = PREVIEW.camera_frames;
const boxes = PREVIEW.boxes;
let idx = 0;
let playing = false;
let viewMode = "camera";
let lastTick = performance.now();

const scrubber = document.getElementById("scrubber");
const frameLabel = document.getElementById("frameLabel");
const hud = document.getElementById("hud");
const btnPlay = document.getElementById("btnPlay");
const btnCam = document.getElementById("btnCam");
const btnOrbit = document.getElementById("btnOrbit");
const rendererTag = document.getElementById("rendererTag");
const metaTag = document.getElementById("metaTag");
scrubber.max = String(Math.max(0, frames.length - 1));
metaTag.textContent = `${{frames.length}} frames @ ${{PREVIEW.fps}}fps | ${{boxes.length}} objects`;

function setMode(m) {{
  viewMode = m;
  btnCam.classList.toggle("active", m === "camera");
  btnOrbit.classList.toggle("active", m === "orbit");
}}
btnCam.onclick = () => setMode("camera");
btnOrbit.onclick = () => setMode("orbit");
btnPlay.onclick = () => {{ playing = !playing; btnPlay.textContent = playing ? "Pause" : "Play"; lastTick = performance.now(); }};
scrubber.oninput = () => {{ idx = parseInt(scrubber.value, 10) || 0; playing = false; btnPlay.textContent = "Play"; }};

function updateHud(fr) {{
  const t = ((fr.f - PREVIEW.start) / PREVIEW.fps).toFixed(2);
  frameLabel.textContent = `F${{String(fr.f).padStart(4, "0")}} (${{t}}s)`;
  scrubber.value = String(idx);
  hud.innerHTML = `Mode: <b>${{viewMode === "camera" ? "Film Camera" : "Free Orbit"}}</b><br>`
    + `Lens: ${{fr.lens_mm.toFixed(1)}}mm (vFOV ${{fr.vfov_deg.toFixed(1)}}&deg;) | Focus: ${{fr.focus.toFixed(2)}}m<br>`
    + `Cam XYZ (Y-up): [${{fr.pos.map(v => v.toFixed(2)).join(", ")}}]`;
}}

// --- Built-in Zero-Dependency 3D Canvas Software Renderer (works 100% offline) ---
function startFallbackCanvas() {{
  rendererTag.textContent = "Offline 3D Wireframe/Bounds";
  const canvas = document.getElementById("fallbackCanvas");
  const ctx = canvas.getContext("2d");
  let yaw = 0.7, pitch = 0.35, dist = Math.max(2.5, PREVIEW.scene_radius * 2.4);
  const center = PREVIEW.scene_center;
  let dragging = false, lx = 0, ly = 0;

  canvas.addEventListener("pointerdown", e => {{ dragging = true; lx = e.clientX; ly = e.clientY; if (viewMode === "camera") setMode("orbit"); }});
  window.addEventListener("pointerup", () => {{ dragging = false; }});
  window.addEventListener("pointermove", e => {{
    if (!dragging) return;
    yaw -= (e.clientX - lx) * 0.008;
    pitch = Math.max(-1.45, Math.min(1.45, pitch + (e.clientY - ly) * 0.008));
    lx = e.clientX; ly = e.clientY;
  }});
  canvas.addEventListener("wheel", e => {{ e.preventDefault(); dist = Math.max(0.5, dist * (1 + e.deltaY * 0.001)); }}, {{ passive: false }});

  const sub = (a,b) => [a[0]-b[0], a[1]-b[1], a[2]-b[2]];
  const dot = (a,b) => a[0]*b[0] + a[1]*b[1] + a[2]*b[2];
  const cross = (a,b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
  const norm = a => {{ const l = Math.hypot(...a) || 1; return [a[0]/l, a[1]/l, a[2]/l]; }};

  const edges = [[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]];

  function loop(now) {{
    if (playing && frames.length > 1) {{
      const step = Math.floor((now - lastTick) / (1000 / PREVIEW.fps));
      if (step > 0) {{ idx = (idx + step) % frames.length; lastTick = now; }}
    }}
    const dpr = window.devicePixelRatio || 1;
    const W = canvas.clientWidth, H = canvas.clientHeight;
    if (canvas.width !== Math.floor(W * dpr) || canvas.height !== Math.floor(H * dpr)) {{
      canvas.width = Math.floor(W * dpr); canvas.height = Math.floor(H * dpr);
    }}
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = "#101216";
    ctx.fillRect(0, 0, W, H);

    const fr = frames[idx];
    updateHud(fr);

    let camPos, camRight, camUp, camFwd, vfov;
    if (viewMode === "camera") {{
      camPos = fr.pos; camRight = fr.right; camUp = fr.up; camFwd = fr.fwd;
      vfov = fr.vfov_deg * Math.PI / 180;
    }} else {{
      camPos = [
        center[0] + dist * Math.cos(pitch) * Math.sin(yaw),
        center[1] + dist * Math.sin(pitch),
        center[2] + dist * Math.cos(pitch) * Math.cos(yaw),
      ];
      camFwd = norm(sub(center, camPos));
      camRight = norm(cross(camFwd, [0, 1, 0]));
      camUp = cross(camRight, camFwd);
      vfov = 45 * Math.PI / 180;
    }}
    const fScale = (H * 0.5) / Math.tan(vfov * 0.5);
    const proj = p => {{
      const d = sub(p, camPos);
      const z = dot(d, camFwd);
      if (z <= 0.02) return null;
      return [W * 0.5 + (dot(d, camRight) / z) * fScale, H * 0.5 - (dot(d, camUp) / z) * fScale, z];
    }};

    // Ground grid
    ctx.strokeStyle = "rgba(120,135,160,0.18)";
    ctx.lineWidth = 1;
    for (let g = -5; g <= 5; g++) {{
      const a = proj([g, 0, -5]), b = proj([g, 0, 5]);
      if (a && b) {{ ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke(); }}
      const c = proj([-5, 0, g]), d = proj([5, 0, g]);
      if (c && d) {{ ctx.beginPath(); ctx.moveTo(c[0], c[1]); ctx.lineTo(d[0], d[1]); ctx.stroke(); }}
    }}

    // Scene object oriented boxes
    for (const bx of boxes) {{
      ctx.strokeStyle = bx.color || "#6aa8d8";
      ctx.lineWidth = 1.25;
      const pts = bx.corners.map(proj);
      for (const [u, v] of edges) {{
        if (pts[u] && pts[v]) {{
          ctx.beginPath(); ctx.moveTo(pts[u][0], pts[u][1]); ctx.lineTo(pts[v][0], pts[v][1]); ctx.stroke();
        }}
      }}
      const c2 = proj(bx.center);
      if (c2) {{
        ctx.fillStyle = "rgba(230,238,250,0.75)";
        ctx.font = "11px sans-serif";
        ctx.fillText(bx.name, c2[0] + 4, c2[1] - 4);
      }}
    }}

    // Camera path & frustum gizmo in orbit mode
    if (viewMode === "orbit" && frames.length > 1) {{
      ctx.strokeStyle = "#f2a65a";
      ctx.lineWidth = 2;
      ctx.beginPath();
      let started = false;
      for (const kf of frames) {{
        const p = proj(kf.pos);
        if (p) {{ if (!started) {{ ctx.moveTo(p[0], p[1]); started = true; }} else ctx.lineTo(p[0], p[1]); }}
      }}
      ctx.stroke();
      const cp = proj(fr.pos);
      const tip = proj([fr.pos[0]+fr.fwd[0]*0.6, fr.pos[1]+fr.fwd[1]*0.6, fr.pos[2]+fr.fwd[2]*0.6]);
      if (cp && tip) {{
        ctx.strokeStyle = "#ff5c5c"; ctx.lineWidth = 2.5;
        ctx.beginPath(); ctx.moveTo(cp[0], cp[1]); ctx.lineTo(tip[0], tip[1]); ctx.stroke();
        ctx.fillStyle = "#ff5c5c"; ctx.beginPath(); ctx.arc(cp[0], cp[1], 4, 0, Math.PI * 2); ctx.fill();
      }}
    }}
    requestAnimationFrame(loop);
  }}
  requestAnimationFrame(loop);
}}

// Attempt Three.js WebGL GLB loader first; cleanly fall back to built-in 3D Canvas if offline.
(async () => {{
  if (!GLB_URL) {{ startFallbackCanvas(); return; }}
  try {{
    const THREE = await import("https://esm.sh/three@0.170.0");
    const {{ OrbitControls }} = await import("https://esm.sh/three@0.170.0/examples/jsm/controls/OrbitControls.js");
    const {{ GLTFLoader }} = await import("https://esm.sh/three@0.170.0/examples/jsm/loaders/GLTFLoader.js");

    const stage = document.getElementById("stage");
    document.getElementById("fallbackCanvas").style.display = "none";
    const renderer = new THREE.WebGLRenderer({{ antialias: true }});
    renderer.setPixelRatio(window.devicePixelRatio || 1);
    renderer.setSize(stage.clientWidth, stage.clientHeight);
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    stage.insertBefore(renderer.domElement, hud);

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x101216);
    scene.add(new THREE.HemisphereLight(0xdbe8ff, 0x2b241f, 1.1));
    const key = new THREE.DirectionalLight(0xfff1dc, 1.8);
    key.position.set(4, 7, 5);
    scene.add(key);
    scene.add(new THREE.GridHelper(10, 20, 0x3a4354, 0x222833));

    const aspect = stage.clientWidth / Math.max(1, stage.clientHeight);
    const filmCam = new THREE.PerspectiveCamera(45, aspect, 0.02, 200);
    const orbitCam = new THREE.PerspectiveCamera(45, aspect, 0.02, 200);
    const c = PREVIEW.scene_center;
    const rad = Math.max(2.0, PREVIEW.scene_radius);
    orbitCam.position.set(c[0] + rad * 1.8, c[1] + rad * 1.1, c[2] + rad * 1.8);
    const controls = new OrbitControls(orbitCam, renderer.domElement);
    controls.target.set(c[0], c[1], c[2]);
    controls.update();

    const helper = new THREE.CameraHelper(filmCam);
    scene.add(helper);

    if (frames.length > 1) {{
      const pts = frames.map(f => new THREE.Vector3(...f.pos));
      const pathLine = new THREE.Line(
        new THREE.BufferGeometry().setFromPoints(pts),
        new THREE.LineBasicMaterial({{ color: 0xf2a65a }})
      );
      scene.add(pathLine);
    }}

    const loader = new GLTFLoader();
    await new Promise((resolve, reject) => loader.load(GLB_URL, gltf => {{ scene.add(gltf.scene); resolve(); }}, undefined, reject));
    rendererTag.textContent = "Three.js WebGL GLB";

    window.addEventListener("resize", () => {{
      const w = stage.clientWidth, h = Math.max(1, stage.clientHeight);
      renderer.setSize(w, h);
      filmCam.aspect = w / h; filmCam.updateProjectionMatrix();
      orbitCam.aspect = w / h; orbitCam.updateProjectionMatrix();
    }});

    const m4 = new THREE.Matrix4();
    function tick(now) {{
      if (playing && frames.length > 1) {{
        const step = Math.floor((now - lastTick) / (1000 / PREVIEW.fps));
        if (step > 0) {{ idx = (idx + step) % frames.length; lastTick = now; }}
      }}
      const fr = frames[idx];
      updateHud(fr);
      filmCam.fov = fr.vfov_deg;
      filmCam.position.set(...fr.pos);
      const r = new THREE.Vector3(...fr.right);
      const u = new THREE.Vector3(...fr.up);
      const b = new THREE.Vector3(-fr.fwd[0], -fr.fwd[1], -fr.fwd[2]);
      m4.makeBasis(r, u, b);
      filmCam.quaternion.setFromRotationMatrix(m4);
      filmCam.updateProjectionMatrix();
      filmCam.updateMatrixWorld(true);
      helper.visible = viewMode === "orbit";
      helper.update();
      controls.update();
      renderer.render(scene, viewMode === "camera" ? filmCam : orbitCam);
      requestAnimationFrame(tick);
    }}
    requestAnimationFrame(tick);
  }} catch (err) {{
    console.warn("Three.js WebGL unavailable, switching to offline Canvas fallback:", err);
    startFallbackCanvas();
  }}
}})();
</script>
</body>
</html>
"""


def parse_args(argv=None):
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--start", type=int, default=1)
    p.add_argument("--end", type=int, default=96)
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--out", default="output/web_preview.html")
    p.add_argument("--embed-glb", action="store_true", help="Embed GLB as base64 inside single HTML file")
    p.add_argument("--no-glb", action="store_true", help="Skip GLB export and emit ultra-light bounds/camera HTML only")
    return p.parse_args(argv)


def main():
    import bpy
    from mathutils import Vector

    t0 = time.time()
    opt = parse_args()
    scene = bpy.context.scene
    cam = scene.camera
    if cam is None:
        raise RuntimeError("No active camera in scene.")

    # 1. Sample camera trajectory across frames
    camera_frames = []
    aspect = scene.render.resolution_x / max(1, scene.render.resolution_y)
    for f in range(opt.start, opt.end + 1):
        scene.frame_set(f)
        basis = blender_cam_basis_to_yup(cam.matrix_world)
        # Compute vertical FOV from Blender camera angle_y (or angle + aspect)
        vfov_rad = getattr(cam.data, "angle_y", None)
        if not vfov_rad:
            hfov = cam.data.angle
            vfov_rad = 2.0 * math.atan(math.tan(hfov * 0.5) / max(0.1, aspect))
        camera_frames.append({
            "f": f,
            **basis,
            "lens_mm": round(float(cam.data.lens), 2),
            "vfov_deg": round(math.degrees(float(vfov_rad)), 2),
            "focus": round(float(cam.data.dof.focus_distance), 3),
        })

    # 2. Extract static/mid-frame bounding boxes for offline Canvas fallback & orbit framing
    scene.frame_set((opt.start + opt.end) // 2)
    boxes = []
    all_pts = []
    palette = ["#6aa8d8", "#8ecae6", "#95d5b2", "#e9c46a", "#f4a261", "#cdb4db"]
    for idx, ob in enumerate(scene.objects):
        if ob.type != "MESH" or ob.hide_render or ob.name.startswith(IGNORE_PREFIXES):
            continue
        mat = ob.matrix_world
        corners_yup = [blender_pos_to_yup(mat @ Vector(p)) for p in ob.bound_box]
        all_pts.extend(corners_yup)
        cx = sum(p[0] for p in corners_yup) / 8.0
        cy = sum(p[1] for p in corners_yup) / 8.0
        cz = sum(p[2] for p in corners_yup) / 8.0
        boxes.append({
            "name": ob.name,
            "center": [round(cx, 4), round(cy, 4), round(cz, 4)],
            "corners": corners_yup,
            "color": palette[idx % len(palette)],
        })

    if all_pts:
        xs = [p[0] for p in all_pts]
        ys = [p[1] for p in all_pts]
        zs = [p[2] for p in all_pts]
        center = [(min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, (min(zs) + max(zs)) * 0.5]
        radius = max(
            math.dist(center, [min(xs), min(ys), min(zs)]),
            math.dist(center, [max(xs), max(ys), max(zs)]),
            0.5,
        )
    else:
        center, radius = [0.0, 0.0, 0.0], 2.0

    # 3. Export lightweight GLB of non-volume meshes
    out_html = Path(opt.out).resolve()
    out_html.parent.mkdir(parents=True, exist_ok=True)
    glb_b64 = None
    glb_rel = None
    glb_bytes = 0

    if not opt.no_glb and hasattr(bpy.ops.export_scene, "gltf"):
        # Select only visible non-volume mesh objects
        for ob in scene.objects:
            ob.select_set(ob.type == "MESH" and not ob.hide_render and not ob.name.startswith(IGNORE_PREFIXES))
        if opt.embed_glb:
            with tempfile.TemporaryDirectory(prefix="web_glb_") as td:
                tmp_glb = Path(td) / "preview.glb"
                bpy.ops.export_scene.gltf(
                    filepath=str(tmp_glb),
                    export_format="GLB",
                    use_selection=True,
                    export_animations=False,
                    export_cameras=False,
                    export_lights=False,
                    export_materials="PLACEHOLDER",
                )
                raw = tmp_glb.read_bytes()
                glb_bytes = len(raw)
                glb_b64 = base64.b64encode(raw).decode("ascii")
        else:
            glb_path = out_html.with_suffix(".glb")
            bpy.ops.export_scene.gltf(
                filepath=str(glb_path),
                export_format="GLB",
                use_selection=True,
                export_animations=False,
                export_cameras=False,
                export_lights=False,
                export_materials="PLACEHOLDER",
            )
            glb_bytes = glb_path.stat().st_size
            glb_rel = glb_path.name

    payload = {
        "start": opt.start,
        "end": opt.end,
        "fps": opt.fps,
        "scene_center": [round(v, 4) for v in center],
        "scene_radius": round(radius, 4),
        "camera_frames": camera_frames,
        "boxes": boxes,
    }
    html_text = build_html(payload, glb_b64=glb_b64, glb_rel_path=glb_rel)
    out_html.write_text(html_text, encoding="utf-8")

    elapsed = round(time.time() - t0, 3)
    report = {
        "html": str(out_html),
        "html_kb": round(out_html.stat().st_size / 1024.0, 1),
        "glb_kb": round(glb_bytes / 1024.0, 1),
        "embed_glb": bool(opt.embed_glb),
        "frames": len(camera_frames),
        "objects": len(boxes),
        "seconds": elapsed,
    }
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
