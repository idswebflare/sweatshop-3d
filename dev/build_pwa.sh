#!/bin/bash
# Builds the installable app into ./pwa (deploy this folder to GitHub Pages)
set -e
cd /home/claude/game
./build_site.sh > /dev/null
mkdir -p pwa/vendor/three/build pwa/vendor/three/examples/jsm/{environments,utils,loaders,libs} pwa/icons
T=node_modules/three
cp $T/build/three.module.min.js pwa/vendor/three/build/
cp $T/examples/jsm/environments/RoomEnvironment.js pwa/vendor/three/examples/jsm/environments/
cp $T/examples/jsm/utils/BufferGeometryUtils.js pwa/vendor/three/examples/jsm/utils/
cp $T/examples/jsm/loaders/GLTFLoader.js pwa/vendor/three/examples/jsm/loaders/
cp $T/examples/jsm/libs/meshopt_decoder.module.js pwa/vendor/three/examples/jsm/libs/
[ -f pwa/icons/icon-512.png ] || python3 make_icons.py
VER=$(date +%Y%m%d%H%M%S)
python3 - "$VER" <<'EOF'
import sys
v=sys.argv[1]
h=open('site/game.html').read()
h=h.replace('"three":"https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.min.js","three/addons/":"https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/"',
            '"three":"./vendor/three/build/three.module.min.js","three/addons/":"./vendor/three/examples/jsm/"')
assert './vendor/three/build' in h
import re,shutil,os
os.makedirs('pwa/assets',exist_ok=True)
for k,f in [('lounge','lounge.glb'),('decor','decor.glb'),('lmLR','lroom_lm.webp'),('lmLF','lfloor_lm.webp'),('lmMF','mfloor_lm.webp')]:
    h,n=re.subn(r'<script type="application/octet-stream" id="as-'+k+r'">[^<]*</script>\n?','',h)
    assert n==1,k
    shutil.copy('site/assets/'+f,'pwa/assets/'+f)
h=h.replace('<!--PWA-->','<link rel="manifest" href="manifest.webmanifest"><link rel="apple-touch-icon" href="icons/apple-180.png">')
open('pwa/index.html','w').write(h)
open('pwa/manifest.webmanifest','w').write('''{"name":"The Sweatshop 3D","short_name":"Sweatshop","description":"First-person office tycoon: bonk slackers, pay wages, climb the tower.","id":"./","start_url":"./","scope":"./","display":"fullscreen","display_override":["fullscreen","standalone"],"orientation":"landscape","background_color":"#05070b","theme_color":"#05070b","icons":[{"src":"icons/icon-192.png","sizes":"192x192","type":"image/png"},{"src":"icons/icon-512.png","sizes":"512x512","type":"image/png"},{"src":"icons/maskable-512.png","sizes":"512x512","type":"image/png","purpose":"maskable"}]}''')
open('pwa/sw.js','w').write('''const V='ss3d-%s';
const CORE=['./','./index.html','./manifest.webmanifest','./icons/icon-192.png','./icons/icon-512.png','./icons/maskable-512.png','./vendor/three/build/three.module.min.js','./vendor/three/examples/jsm/environments/RoomEnvironment.js','./vendor/three/examples/jsm/utils/BufferGeometryUtils.js','./vendor/three/examples/jsm/loaders/GLTFLoader.js','./vendor/three/examples/jsm/libs/meshopt_decoder.module.js'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(CORE.map(u=>new Request(u,{cache:'reload'})))).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==V).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
// the game page itself: always try the network first so updates show up straight away; saved copy only when offline
const isPage=(r,u)=>r.mode==='navigate'||u.pathname.endsWith('/')||u.pathname.endsWith('/index.html')||u.pathname.endsWith('.webmanifest');
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET')return;const u=new URL(r.url);const same=u.origin===location.origin,font=/fonts\.(googleapis|gstatic)\.com$/.test(u.hostname);if(!same&&!font)return;
 if(same&&isPage(r,u)){e.respondWith(caches.open(V).then(async c=>{try{const res=await Promise.race([fetch(new Request(r,{cache:'no-cache'})),new Promise((_,x)=>setTimeout(()=>x(new Error('slow')),6000))]);if(res&&res.ok){c.put(r,res.clone());if(!u.pathname.endsWith('.webmanifest')){c.put('./index.html',res.clone());c.put('./',res.clone())}}return res}catch(err){return (await c.match(r,{ignoreSearch:true}))||(await c.match('./index.html'))||Response.error()}}));return}
 e.respondWith(caches.open(V).then(async c=>{const hit=await c.match(r,{ignoreSearch:true});if(hit)return hit;const res=await fetch(r);if(res&&(res.ok||res.type==='opaque'))c.put(r,res.clone());return res}))});
''' % v)
print('pwa built', v)
EOF
touch pwa/.nojekyll
du -sh pwa; ls -R pwa | head -30
