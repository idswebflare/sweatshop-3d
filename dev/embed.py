import base64,sys
html=open('site/index.html').read()
parts=[]
for k,f in [('room','room.glb'),('desk','desk.glb'),('char','char.glb'),('lmRoom','room_lm.webp'),('lmFloor','floor_lm.webp'),('lmDesk','desk_lm.webp'),('lounge','lounge.glb'),('decor','decor.glb'),('lmLR','lroom_lm.webp'),('lmLF','lfloor_lm.webp'),('lmMF','mfloor_lm.webp')]:
    d=open('site/assets/'+f,'rb').read()
    parts.append(f'<script type="application/octet-stream" id="as-{k}">{base64.b64encode(d).decode()}</script>')
assert html.count('<!--ASSETS-->')==1
html=html.replace('<!--ASSETS-->','\n'.join(parts))
open('site/game.html','w').write(html);print('game.html',len(html)//1024,'KB')
