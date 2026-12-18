import sys,json,struct,base64
src,dst=sys.argv[1],sys.argv[2]
b=open(src,'rb').read();assert b[:4]==b'glTF'
off=12;j=None;bin_=None
while off<len(b):
    ln,typ=struct.unpack('<II',b[off:off+8]);chunk=b[off+8:off+8+ln];off+=8+ln
    if typ==0x4E4F534A:j=json.loads(chunk)
    elif typ==0x004E4942:bin_=chunk
for i,buf in enumerate(j['buffers']):
    if 'uri' not in buf and not buf.get('extensions',{}).get('EXT_meshopt_compression',{}).get('fallback'):
        buf['uri']='data:application/octet-stream;base64,'+base64.b64encode(bin_[:buf['byteLength']]).decode()
        break
open(dst,'w').write(json.dumps(j,separators=(',',':')))
print(dst,len(b)//1024,'KB ->',len(open(dst).read())//1024,'KB')
