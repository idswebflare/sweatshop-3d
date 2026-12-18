# The Sweatshop 3D

A first-person office tycoon. You're the boss: bonk slackers for coins, hire staff, pay wages, dodge HR and the cameras, and take over the tower floor by floor.

**Play:** https://idswebflare.github.io/sweatshop-3d/

On Android, open the link in Chrome and choose **Install app** to put it on your home screen. It runs full screen, works offline after the first load, and keeps your progress on the phone. Settings → Backup save gives you a code to move your company to another device.

## Repo layout
- `index.html`, `sw.js`, `manifest.webmanifest`, `icons/`, `vendor/` — the deployed app (GitHub Pages serves this folder as-is)
- `dev/game_source.html` — game source before the 3D assets are embedded
- `dev/blender/` — Blender (bpy) scripts that model the office, desks and characters and bake the lighting
- `dev/build/` — scripts that compress the models, embed them and build the app
