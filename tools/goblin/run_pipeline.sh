#!/bin/bash
set -euo pipefail

# Reproducible goblin pipeline: blockout -> voxel shell -> sculpt -> decimate
# -> materials/club -> GLB -> preview.
CDIR="$(cd "$(dirname "$0")" && pwd)"
CLIENT="$HOME/.codex/local/blender-mcp-npm/blender-mcp-client.mjs"
SERVER="$HOME/.codex/local/blender-mcp-npm/node_modules/@three-ws/blender-mcp/src/index.js"
PROJECT="/Users/mac/Documents/code/game3"

run() {
  local script="$1" args="$2"
  node "$CLIENT" "$SERVER" blender_run_python "$(jq -n --rawfile c "$CDIR/$script" '{code:$c, '"$args"'}')"
}

echo "== Stage 1: quad blockout (single manifold cage)"
run "01_blockout.py" ""

echo "== Stage 2: voxel fusion + sculpt + decimate + materials + club + export"
run "07_final.py" ""

echo "== Preview render"
node "$CLIENT" "$SERVER" blender_render \
  '{"input":"'"$PROJECT"'/assets/models/goblin_melee.glb","output":"'"$PROJECT"'/assets/blender-mcp/goblin_melee_preview.png","views":4,"samples":20,"resolution":[1024,1024]}'

echo "Done. GLB: $PROJECT/assets/models/goblin_melee.glb"
