import json, struct, math, sys
raw = open(sys.argv[1] if len(sys.argv) > 1 else 'player_m4a1_clips.glb', 'rb').read()
ln = struct.unpack('<I', raw[12:16])[0]
g = json.loads(raw[20:20+ln]); bo = 20+ln+8
def acc(i):
    a = g['accessors'][i]; bv = g['bufferViews'][a['bufferView']]
    off = bo + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    comp = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]
    fmt = {5126: 'f', 5123: 'H', 5125: 'I'}[a['componentType']]
    sz = struct.calcsize(fmt)
    return [struct.unpack_from('<'+fmt*comp, raw, off+j*comp*sz) for j in range(a['count'])]
nodes = g['nodes']
for anim in g['animations']:
    worst = (0, '', 0); seam_worst = (0, '')
    for ch in anim['channels']:
        if ch['target']['path'] != 'rotation': continue
        node = nodes[ch['target']['node']]['name'].replace('mixamorig:', '')
        s = anim['samplers'][ch['sampler']]
        qs = acc(s['output'])
        if len(qs) < 3: continue
        for i in range(1, len(qs)):
            d = abs(sum(a*b for a, b in zip(qs[i], qs[i-1])))
            ang = 2*math.degrees(math.acos(min(1, d)))
            if ang > worst[0]: worst = (ang, node, i)
        d = abs(sum(a*b for a, b in zip(qs[0], qs[-1])))
        seam = 2*math.degrees(math.acos(min(1, d)))
        if seam > seam_worst[0]: seam_worst = (seam, node)
    print(f"{anim['name']:18s} maxstep {worst[0]:6.1f}deg {worst[1]}@{worst[2]}  seam {seam_worst[0]:6.1f}deg {seam_worst[1]}")
