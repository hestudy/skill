# 3D & Interactive Game Reference

Inspect every item below on rendered frames and during live interaction—both in wide establishing shots and zoomed-in close-ups.

## 1. Secondary & natural details (the giveaway zone)

Zoom into background and supporting elements that default builds phone in:
- **Foliage & trees**: check silhouettes, branch layering, and needle/leaf volume from multiple angles; replace stacked primitive cones or uniform spheres with varied silhouettes and organic clusters.
- **Water & reflective surfaces**: inspect specular response, Fresnel reflection angle, shoreline transitions, and ripple scale; avoid flat tinted planes or repetitive plastic sine waves.
- **Terrain, rocks & props**: check organic bevels and roughness variation on stones, wood, and ground; replace sharp low-poly facets with natural contours and grounded contact where props meet terrain.

## 2. Lighting, atmosphere & color pipeline

- **Hero light placement**: verify the primary light (sun, moon, key lamp) sculpts the hero subject with rim/side contrast rather than sitting awkwardly behind the camera or blowing out the frame.
- **Highlight & shadow balance**: check bright sources (sun disc, flames, lamps) for harsh white-out clipping, and check foreground shadows so dark zones stay readable rather than crushed solid black.
- **Depth & framing**: verify atmospheric haze/fog separates foreground, midground, and background planes without muddying the hero silhouette, and confirm foreground trees/props never accidentally block key camera views.

## 3. Close-up geometry & UV integrity

Orbit close to hero structures and props and inspect for:
- **Texture orientation & end-caps**: verify wood grain runs along planks/logs (not sideways), cut ends show proper end-grain/caps, and curved meshes hide UV seams.
- **Grounding & clipping**: verify stairs, pillars, rocks, and props sit solidly on sloped terrain (no floating gaps) and structural beams/frames never interpenetrate windows, doors, or nearby meshes.
- **Interior & layered depth**: behind windows, doorways, or translucent panels, include real recessed depth and warm/cool light falloff rather than flat painted stickers.

## 4. Motion, playback & real playtesting

- **Play it like a player**: test actual camera orbit, WASD/free-roam navigation, view presets, collision bounds, and interactive toggles (lights, doors, triggers).
- **Frame-by-frame motion check**: inspect consecutive frames during camera transitions, swaying foliage, water animation, flames, or particles for flickering, z-fighting, popping, or unnatural stiffness.
- **Camera settle & performance**: verify camera transitions actually reach their targets smoothly, confirm zero console/WebGL errors, and report real FPS/responsiveness honestly (noting clearly if verified under headless software WebGL vs hardware GPU).
