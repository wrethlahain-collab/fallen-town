import bpy, math, os
from mathutils import Vector, Matrix, Quaternion

OUT='/home/hatch/workspace/player-m4-equip'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/home/hatch/workspace/user/files/cleaned_model_0_z52u.glb')
# stray icosphere in upload - hide it (not part of character)
for o in list(bpy.data.objects):
    if o.name=='Icosphere': bpy.data.objects.remove(o,do_unlink=True)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
bpy.ops.import_scene.gltf(filepath='/home/hatch/workspace/shop-prototype/aim-test/assets/props/m4a1.glb')
gun=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('m4_')]
# parent gun parts to empty, scale to character (char ~0.99 tall ~1.75m => rifle 0.84m => 0.475; use 0.50, hands are large)
empty=bpy.data.objects.new('M4A1',None); bpy.context.scene.collection.objects.link(empty)
for o in gun:
    mw=o.matrix_world.copy(); o.parent=empty; o.matrix_world=mw
empty.scale=(0.48,0.48,0.48)
# grip local centre ~(0,0.08,-0.09); want grip at R hand target below
# v2 annotation: rifle slightly farther from body (forward -Y), butt in crook of shoulder
GRIP=Vector((-0.076,-0.098,0.737))
empty.location=GRIP-Vector((0,0.08,-0.09))*0.48
bpy.context.view_layer.update()
print('gun loc',empty.location,'muzzle y',empty.location.y-0.553*0.5,'butt y',empty.location.y+0.408*0.5)

def pb(n): return arm.pose.bones['mixamorig:'+n]
def upd(): bpy.context.view_layer.update()
def world_head(n): upd(); return arm.matrix_world @ pb(n).head
def rotate_world(n,axis,deg,pivot=None):
    upd(); p=pb(n)
    m=arm.matrix_world @ p.matrix
    piv=pivot if pivot is not None else m.translation
    R=Matrix.Translation(piv) @ Matrix.Rotation(math.radians(deg),4,axis) @ Matrix.Translation(-piv)
    p.matrix=arm.matrix_world.inverted() @ (R @ m); upd()

# bladed stance: hips yaw, spine counter a bit, head back to target (-Y)
# facing -Y; turn left side forward = rotate around Z by -28? test sign via shoulder pos
rotate_world('Hips','Z',-34)
rotate_world('Spine','Z',6); rotate_world('Spine1','Z',6); rotate_world('Spine2','Z',4)
rotate_world('Neck','Z',8); rotate_world('Head','Z',6)
rotate_world('Spine2','X',-6)
rotate_world('Neck','X',13); rotate_world('Head','X',7); rotate_world('Head','Y',13); rotate_world('Neck','Y',7)
rotate_world('Spine1','Z',-3); rotate_world('Spine2','Z',-3)  # square shoulders a touch, left shoulder reaches grip
print('Lshoulder',world_head('LeftArm'),'Rshoulder',world_head('RightArm'),'head',world_head('Head'))

def aim(n,target):
    upd(); p=pb(n); head=arm.matrix_world@p.head; tail=arm.matrix_world@p.tail
    cur=(tail-head).normalized(); des=(Vector(target)-head).normalized()
    axis=cur.cross(des)
    if axis.length<1e-5: return
    ang=math.degrees(math.acos(max(-1,min(1,cur.dot(des)))))
    rotate_world(n,tuple(axis.normalized()),ang,pivot=head)
def limb(upper,fore,pole,hand):
    upd(); S=arm.matrix_world@pb(upper).head; T=Vector(hand)
    L1=pb(upper).length; L2=pb(fore).length
    d=min((T-S).length,(L1+L2)*0.995); dirv=(T-S).normalized(); T=S+dirv*d
    a=(L1*L1-L2*L2+d*d)/(2*d); h=math.sqrt(max(0,L1*L1-a*a))
    pd=Vector(pole)-dirv*Vector(pole).dot(dirv); pd.normalize()
    elbow=S+dirv*a+pd*h
    print(upper,'S',[round(x,3) for x in S],'elbow',[round(x,3) for x in elbow],'T',[round(x,3) for x in T],'L',round(L1,3),round(L2,3))
    aim(upper,elbow); aim(fore,T)
upd(); _m=arm.matrix_world@pb('Hips').matrix; _m.translation.z-=0.035; pb('Hips').matrix=arm.matrix_world.inverted()@_m; upd()
# green-box grip point: forward handguard, palm UP underneath it
HG=Vector((-0.076,-0.238,0.803))  # handguard centre at grip (after rifle shift)
WRIST_L=Vector((-0.018,-0.215,0.769))  # left wrist below/+X side of handguard
print('handguard grip',HG,'grip',GRIP,'wristL',WRIST_L)
WRIST_R=Vector((-0.085,-0.043,0.719))  # v5: hand a bit left (+X), firmly on grip; wrist behind grip
limb('RightArm','RightForeArm',Vector((-0.6,0.35,-1)),WRIST_R)
limb('LeftArm','LeftForeArm',Vector((0.7,0.25,-1)),WRIST_L)
limb('LeftUpLeg','LeftLeg',Vector((0,-1,0.15)),Vector((0.10,-0.15,0.045)))
limb('RightUpLeg','RightLeg',Vector((0,-1,0.15)),Vector((-0.13,0.16,0.045)))
for n in ['LeftHand','RightHand','LeftFoot','RightFoot','Head']:
    print(n,[round(x,3) for x in world_head(n)])
# Left hand palm UP under handguard: bone Y (wrist->knuckles) points -X across
# the underside, local Z (back of hand) points down, local X forward (-Y).
def set_bone_world(n,loc,xaxis,yaxis,zaxis):
    upd(); p=pb(n)
    yv=Vector(yaxis).normalized(); zv=Vector(zaxis)-yv*Vector(zaxis).dot(yv); zv.normalize(); xv=yv.cross(zv)
    m=Matrix.Identity(4)
    for i,ax in enumerate([xv,yv,zv]):
        a=Vector(ax).normalized()
        m[0][i],m[1][i],m[2][i]=a.x,a.y,a.z
    m.translation=Vector(loc)
    p.matrix=arm.matrix_world.inverted() @ m; upd()
set_bone_world('LeftHand',WRIST_L,(0.18,-0.98,0.05),(-0.97,-0.18,0.14),(0.03,0.16,-0.99))
# v5: right-hand local axes measured from rig: Y=wrist->fingers, Z=index->pinky
# spread, X=palm side. Fingers point forward over grip front, spread runs
# index(top)->pinky(bottom) down the grip slant, palm (+X local) faces +X/left
# into the grip, back of hand outward (-X). v4 had Z up = palm-down twist.
set_bone_world('RightHand',WRIST_R,(0,0,0),(0.05,-0.95,0.28),(0,0.28,-0.96))
# fingers closed around handguard: curl up the far (-X) side, rotation about gun axis Y
# fingers closed around handguard: curl up the far (-X) side, rotation about gun axis Y
for f,base in [('Index',30),('Middle',34),('Ring',38),('Pinky',44)]:
    rotate_world(f'LeftHand{f}1','Y',base)
    rotate_world(f'LeftHand{f}2','Y',52)
    rotate_world(f'LeftHand{f}3','Y',44)
# thumb up the near (+X) side, pointing forward along handguard
rotate_world('LeftHandThumb1','X',-16); rotate_world('LeftHandThumb1','Z',32)
rotate_world('LeftHandThumb2','X',-10)
# right fingers closed around pistol grip: curl about knuckle-row axis
# (world -spread = (0,-0.28,0.96)) so fingertips wrap front -> left side.
# Index set with the rest per annotation (no extended trigger finger).
CURL=(0,-0.28,0.96)
for f,base in [('Index',46),('Middle',52),('Ring',56),('Pinky',60)]:
    rotate_world(f'RightHand{f}1',CURL,base)
    rotate_world(f'RightHand{f}2',CURL,58)
    rotate_world(f'RightHand{f}3',CURL,42)
# thumb wraps the far (+X) side, pointing forward/up along receiver
rotate_world('RightHandThumb1','Z',28)
rotate_world('RightHandThumb2','Z',18)
for n in ['LeftHand','LeftHandIndex1','LeftHandIndex3','LeftHandMiddle3','LeftHandThumb1','LeftHandThumb3','RightHand','RightHandIndex1','RightHandIndex3','RightHandMiddle3','RightHandThumb1','RightHandThumb2','RightHandThumb3']:
    print('CHK',n,[round(x,3) for x in world_head(n)],'tail',[round(x,3) for x in (arm.matrix_world@pb(n).tail)])

# ground + lights + world
bpy.ops.mesh.primitive_plane_add(size=8,location=(0,0,0))
g=bpy.context.object; m=bpy.data.materials.new('ground'); m.use_nodes=True
m.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(0.16,0.18,0.16,1)
m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=1
g.data.materials.append(m)
w=bpy.data.worlds.new('W'); bpy.context.scene.world=w; w.use_nodes=True
w.node_tree.nodes['Background'].inputs[0].default_value=(0.55,0.62,0.70,1)
w.node_tree.nodes['Background'].inputs[1].default_value=0.7
for loc,energy in [((-2,-2,3),900),((2,1,2.5),500),((0,2,2),350)]:
    ld=bpy.data.lights.new('L','AREA'); ld.energy=energy; ld.shape='DISK'; ld.size=2
    lo=bpy.data.objects.new('L',ld); lo.location=loc; bpy.context.scene.collection.objects.link(lo)
    lo.rotation_euler=(Vector((0,0,0.6))-Vector(loc)).to_track_quat('-Z','Y').to_euler()

sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.samples=int(os.environ.get('SAMPLES','24')); sc.cycles.device='CPU'
sc.render.resolution_x=900; sc.render.resolution_y=1100
cam=bpy.data.cameras.new('C'); cam.lens=55
co=bpy.data.objects.new('C',cam); bpy.context.scene.collection.objects.link(co); sc.camera=co
def shot(name,loc,look,lens=55,res=(900,1100)):
    if os.environ.get('ONLY') and name not in os.environ['ONLY'].split(','): return
    cam.lens=lens; sc.render.resolution_x,sc.render.resolution_y=res
    co.location=loc
    co.rotation_euler=(Vector(look)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=os.path.join(OUT,'plates',name+'.png')
    bpy.ops.render.render(write_still=True)
    print('shot',name)
#shot('plate5_front',(-0.15,-2.6,0.75),(0,-0.05,0.55))
#shot('plate5_side',(-2.6,-0.35,0.75),(0,-0.05,0.55))
#shot('plate5_ots',(-0.48,0.78,1.02),(-0.05,-0.55,0.66),lens=42)
#shot('plate5_hands',(-0.72,-0.92,0.92),(-0.07,-0.20,0.72),lens=70,res=(880,640))
#shot('plate5_threequarter',(-1.7,-1.9,1.0),(0,-0.05,0.55))
# bake approved pose as 1-frame action so GLB carries it
arm.animation_data_create(); act=bpy.data.actions.new('ApprovedGrip'); arm.animation_data.action=act
for pbone in arm.pose.bones:
    pbone.keyframe_insert('location',frame=1); pbone.keyframe_insert('rotation_quaternion',frame=1); pbone.keyframe_insert('scale',frame=1)
bpy.context.scene.frame_set(1)
# export equipped glb (pose baked as rest? keep armature+pose via export apply? just export scene)
bpy.ops.export_scene.gltf(filepath='/home/hatch/workspace/player-director/player_m4a1_posed.glb',export_format='GLB')
print('DONE')
