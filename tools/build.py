import base64,json,os,struct
os.chdir(os.path.dirname(os.path.abspath(__file__)))
def data(p,fix=None):
 s=open(p).read()
 if fix:s=fix(s)
 return "data:text/javascript;base64,"+base64.b64encode(s.encode()).decode()
E='../elf-duo-arena/'
imports={"three":data(E+'three.module.js'),
 "three/addons/loaders/GLTFLoader.js":data(E+'GLTFLoader.js',lambda s:s.replace("from '../utils/BufferGeometryUtils.js'","from 'three/addons/utils/BufferGeometryUtils.js'")),
 "three/addons/utils/BufferGeometryUtils.js":data(E+'BufferGeometryUtils.js')}
t=open('template.html').read()
raw=open('player_m4a1_clips.glb','rb').read()
# extract embedded textures as data URIs: panel-safe (no blob URLs)
ln=struct.unpack('<I',raw[12:16])[0]; gj=json.loads(raw[20:20+ln])
bin_off=20+ln+8
bin_len=struct.unpack('<I',raw[20+ln:20+ln+4])[0]
bin_data=raw[bin_off:bin_off+bin_len]
def img_uri(name):
 for im in gj['images']:
  if im.get('name')==name:
   bv=gj['bufferViews'][im['bufferView']]
   data=raw[bin_off+bv.get('byteOffset',0):bin_off+bv.get('byteOffset',0)+bv['byteLength']]
   return 'data:'+im['mimeType']+';base64,'+base64.b64encode(data).decode()
 raise SystemExit('texture not found '+name)
tex_player=img_uri('J_character_3d_model_basecolor')
tex_polymer=img_uri('tex_polymer')
# Strip embedded images from the shipped GLB: GLTFLoader turns them into
# blob URLs (panel-hostile) and re-decodes them on every enemy parse.
# Textures ride as data URIs instead. Rebuild the binary chunk without
# the image bufferViews and remap accessor indices.
img_views={im['bufferView'] for im in gj.get('images',[])}
remap={};new_views=[];new_bin=bytearray()
for i,bv in enumerate(gj['bufferViews']):
 if i in img_views: continue
 off=bv.get('byteOffset',0);chunk=bin_data[off:off+bv['byteLength']]
 while len(new_bin)%4: new_bin.append(0)
 nb=dict(bv);nb['byteOffset']=len(new_bin);new_bin+=chunk
 remap[i]=len(new_views);new_views.append(nb)
gj['bufferViews']=new_views
for a in gj['accessors']:
 if 'bufferView' in a: a['bufferView']=remap[a['bufferView']]
for m in gj['materials']:
 pbr=m.get('pbrMetallicRoughness',{})
 pbr.pop('baseColorTexture',None);pbr.pop('metallicRoughnessTexture',None)
for k in ('images','textures','samplers'): gj.pop(k,None)
gj['buffers'][0]['byteLength']=len(new_bin)
js=json.dumps(gj,separators=(',',':')).encode()
while len(js)%4: js+=b' '
while len(new_bin)%4: new_bin.append(0)
stripped=(b'glTF'+struct.pack('<II',2,12+8+len(js)+8+len(new_bin))
 +struct.pack('<I',len(js))+b'JSON'+js
 +struct.pack('<I',len(new_bin))+b'BIN\x00'+bytes(new_bin))
print('glb MB',round(len(raw)/1e6,2),'->',round(len(stripped)/1e6,2))
glb=base64.b64encode(stripped).decode()
out=t.replace('__IMPORTMAP__',json.dumps({"imports":imports})).replace('__GLB_B64__',glb).replace('__TEX_PLAYER__',tex_player).replace('__TEX_POLYMER__',tex_polymer)
open('index.html','w').write(out)
print('index.html MB',round(os.path.getsize('index.html')/1e6,2))
