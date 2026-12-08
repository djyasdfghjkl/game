# Goblin melee pipeline

Validated recipe for the WeChat/Cocos melee goblin, driven through the local
Blender MCP (`blender_run_python`).

## Stages

1. `01_blockout.py` — one connected quad cage from rings (no floating
   primitives). 396 verts / 858 tris.
2. `07_final.py` — voxel remesh to one closed shell → analytic sculpt
   (grab/clay/pinch) → smooth → Decimate to budget → material groups →
   independent club mesh → `assets/models/goblin_melee.glb`.
3. `blender_render` 4-view preview for the gate check.

## Gates

- Body ≤ 3,500 tris, club ≤ 400 tris. Current: body 3,216, club 344 (3,560 total).
- Voxel output must be one connected component with zero non-manifold edges
  (verified via bmesh before sculpting).
- Export: GLB, Y-up, applied transforms, metres, materials exported.

## Traps that were fixed

- Sculpt falloff was inverted (`smoothstep(d/r)` peaks at the rim), which
  collapsed the whole body toward the nose. It must peak at the center:
  `t = 1 - d/r; t*t*(3-2*t)`.
- `ellipsis`/QuadriFlow silently emits only one island on non-manifold input.
  Feed it only closed shells, or use Decimate instead.
- Blender 5.2 renamed QuadriFlow props: `target_faces` not `count_faces`.
- Metaball `radius` is a field-of-influence; elements must overlap tightly or
  limbs detach. `skin` modifier output is not manifold (multi-component).
