#!/bin/bash
set -e
cd /home/claude/game
O=/home/claude/blend/out; A=site/assets
cp The_Sweatshop_3D.html site/index.html
for f in room desk char; do [ -f $O/$f.glb ] && npx gltfpack -i $O/$f.glb -o $A/$f.glb -cc -noq -kn -km -kv 2>&1 | grep -v "^$" | tail -1; done
for f in room floor desk; do [ -f $O/${f}_lm.webp ] && cp $O/${f}_lm.webp $A/; done
ls -la $A
python3 embed.py
