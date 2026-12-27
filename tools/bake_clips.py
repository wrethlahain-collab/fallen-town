import bpy, os, math, json
from mathutils import Vector, Matrix, Quaternion

ROOT=os.path.expanduser('~/workspace/player-director')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene; scene.render.fps=30; scene.render.fps_base=1.0

# --- target: Johnathan's Mixamo player + M4A1, approved plate5 grip ---
bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT,'player_m4a1_posed.glb'))
tgt=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
# capture approved pose (ApprovedGrip frame 1)
def set_action(arm,act):
    if not arm.animation_data: arm.animation_data_create()
    for tr in arm.animation_data.nla_tracks: tr.mute=True
    arm.animation_data.action=act
    if act and act.slots:
        try: arm.animation_data.action_slot=act.slots[0]
        except Exception: pass
set_action(tgt,bpy.data.actions['ApprovedGrip']); scene.frame_set(1); bpy.context.view_layer.update()
APPROVED={pb.name:pb.matrix.copy() for pb in tgt.pose.bones}          # armature-space matrices
APPROVED_BASIS={pb.name:(pb.location.copy(),pb.rotation_quaternion.copy()) for pb in tgt.pose.bones}
tgt_rest={b.name:b.matrix_local.copy() for b in tgt.data.bones}
tgt_head_rest={b.name:b.head_local.copy() for b in tgt.data.bones}
def clear_pose(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode='QUATERNION'; pb.rotation_quaternion=(1,0,0,0); pb.location=(0,0,0); pb.scale=(1,1,1)
def restore_approved():
    for pb in tgt.pose.bones:
        pb.rotation_mode='QUATERNION'
        pb.location,pb.rotation_quaternion=APPROVED_BASIS[pb.name][0].copy(),APPROVED_BASIS[pb.name][1].copy()
    bpy.context.view_layer.update()

# --- drivers: Quaternius UAL1+2 (CC0) ---
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath='/home/hatch/workspace/asset-library/quaternius/Universal Animation Library (Standard)/Universal Animation Library[Standard]/Unreal-Godot/UAL1_Standard.glb')
ual1=[o for o in bpy.data.objects if o.type=='ARMATURE' and o not in before][0]
before=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath='/home/hatch/workspace/woodelf-bow-proto/Universal Animation Library 2[Standard]/Unreal-Godot/UAL2_Standard.glb')
ual2=[o for o in bpy.data.objects if o.type=='ARMATURE' and o not in before][0]
for o in list(bpy.data.objects):
    if o.name.startswith('Mannequin'): bpy.data.objects.remove(o,do_unlink=True)
for o in (ual1,ual2): o.hide_render=True; o.hide_viewport=False
# hide exported ground plane from posed glb
for o in bpy.data.objects:
    if o.name=='Plane': o.hide_render=True

MAP={'pelvis':'Hips','spine_01':'Spine','spine_02':'Spine1','spine_03':'Spine2','neck_01':'Neck','Head':'Head'}
for ds,ts in [('l','Left'),('r','Right')]:
    MAP[f'clavicle_{ds}']=ts+'Shoulder'; MAP[f'upperarm_{ds}']=ts+'Arm'
    MAP[f'lowerarm_{ds}']=ts+'ForeArm'; MAP[f'hand_{ds}']=ts+'Hand'
    MAP[f'thigh_{ds}']=ts+'UpLeg'; MAP[f'calf_{ds}']=ts+'Leg'
    MAP[f'foot_{ds}']=ts+'Foot'; MAP[f'ball_{ds}']=ts+'ToeBase'
def T(n): return 'mixamorig:'+n
LOWER=['Hips']+[s+b for s in ('Left','Right') for b in ('UpLeg','Leg','Foot','ToeBase')]
TORSO=['Spine','Spine1','Spine2','Neck','Head','LeftShoulder','RightShoulder']
# torso keeps approved aim stance dominant; clip adds life (weight = clip share)
TORSO_CLIP_W={'Spine':0.45,'Spine1':0.45,'Spine2':0.5,'Neck':0.35,'Head':0.35,'LeftShoulder':0.4,'RightShoulder':0.4}
def depth(arm,n):
    d=0; b=arm.data.bones[n]
    while b.parent: b=b.parent; d+=1
    return d
ORDER=sorted(MAP.values(),key=lambda n:depth(tgt,T(n)))
SCALE=(tgt.data.bones[T('LeftUpLeg')].length+tgt.data.bones[T('LeftLeg')].length)/(
       ual1.data.bones['thigh_l'].length+ual1.data.bones['calf_l'].length)
print('SCALE',round(SCALE,4))

def bake_ual(driver,src_name,out_name,mask,ground_offset=0.0):
    act=bpy.data.actions[src_name]
    set_action(driver,act)
    if tgt.animation_data: tgt.animation_data_clear()
    tgt.animation_data_create(); restore_approved()
    drv_rest={b.name:b.matrix_local.copy() for b in driver.data.bones}
    drv_head_rest={b.name:b.head_local.copy() for b in driver.data.bones}
    s,e=act.frame_range; dur=(e-s)/30.0; n=max(2,int(round(dur*30))+1)  # glTF import already at scene 30fps
    metrics={'frames':n,'duration':round(dur,3),'low':[],'knee_max':0,'knee_min':180}
    for of in range(1,n+1):
        sf=s+(of-1)
        scene.frame_set(int(math.floor(sf)),subframe=sf-math.floor(sf)); bpy.context.view_layer.update()
        dp=driver.pose.bones['pelvis']
        delta_pos=(dp.head-drv_head_rest['pelvis'])*SCALE
        delta_pos.x*=0.6; delta_pos.y=0.0; delta_pos.z+=ground_offset  # in-place: keep sway+bob, root travels in game
        desired={}
        for dn,tn in MAP.items():
            if tn not in mask: continue
            db=driver.pose.bones[dn]
            delta=db.matrix.to_3x3() @ drv_rest[dn].to_3x3().inverted()
            base=delta @ tgt_rest[T(tn)].to_3x3()
            if tn not in ('Hips','Head'):
                d_src=(db.tail-db.head)
                if d_src.length>1e-6:
                    d_src.normalize(); d_cur=(base@Vector((0,1,0))).normalized()
                    if d_cur.dot(d_src)>-0.999:
                        base=d_cur.rotation_difference(d_src).to_matrix() @ base
            if tn in TORSO_CLIP_W:  # blend toward approved aim stance
                qa=APPROVED[T(tn)].to_quaternion(); qc=base.to_quaternion()
                if qa.dot(qc)<0: qc.negate()
                base=qa.slerp(qc,TORSO_CLIP_W[tn]).to_matrix()
            desired[tn]=base
        for tn in ORDER:
            if tn not in desired: continue
            pb=tgt.pose.bones[T(tn)]; head=pb.head.copy()
            if tn=='Hips': head=tgt_head_rest[T('Hips')]+delta_pos
            pb.matrix=Matrix.Translation(head) @ desired[tn].to_4x4()
            bpy.context.view_layer.update()
        for tn in ORDER:
            if tn not in desired: continue
            pb=tgt.pose.bones[T(tn)]; pb.rotation_mode='QUATERNION'
            pb.keyframe_insert('rotation_quaternion',frame=of)
            if tn=='Hips': pb.keyframe_insert('location',frame=of)
        metrics['low'].append(min(min(tgt.pose.bones[T(f)].head.z,tgt.pose.bones[T(f)].tail.z) for f in ('LeftFoot','RightFoot','LeftToeBase','RightToeBase')))
        for s_ in ('Left','Right'):
            a=(tgt.pose.bones[T(s_+'Leg')].head-tgt.pose.bones[T(s_+'UpLeg')].head)
            b=(tgt.pose.bones[T(s_+'Foot')].head-tgt.pose.bones[T(s_+'Leg')].head)
            flex=math.degrees(a.angle(b)); metrics['knee_max']=max(metrics['knee_max'],flex); metrics['knee_min']=min(metrics['knee_min'],flex)
    new=tgt.animation_data.action; new.name=out_name; new.use_fake_user=True
    low=sorted(metrics.pop('low')); metrics['foot_p10']=round(low[int(len(low)*0.10)],4)
    metrics['knee_max']=round(metrics['knee_max'],1); metrics['knee_min']=round(metrics['knee_min'],1)
    return new,metrics

# --- ACCAD BVH position retarget (side-steps + backwalk), CC BY 3.0 ---
SEG={'Hips':('ToSpine','Spine'),'Spine':('ToSpine','Spine'),'Spine1':('Spine','Spine1'),
     'Spine2':('Spine1','Neck'),'Neck':('Neck','Head'),'Head':('Head',None)}
for ts,S in (('Left','Left'),('Right','Right')):
    SEG[ts+'Shoulder']=(S+'Shoulder',S+'Arm'); SEG[ts+'UpLeg']=(S+'UpLeg',S+'Leg')
    SEG[ts+'Leg']=(S+'Leg',S+'Foot'); SEG[ts+'Foot']=(S+'Foot',S+'ToeBase'); SEG[ts+'ToeBase']=(S+'ToeBase',None)
def bake_accad(path,out_name,mask,s0,s1,ground_offset=0.0,travel_keep=0.25):
    before=set(bpy.data.objects)
    bpy.ops.import_anim.bvh(filepath=path,global_scale=0.01,frame_start=1,use_cyclic=False,rotate_mode='NATIVE',axis_forward='-Z',axis_up='Y')
    src=[o for o in bpy.data.objects if o not in before and o.type=='ARMATURE'][0]
    src.hide_render=True; src.hide_viewport=False
    leg_src=src.data.bones['LeftUpLeg'].length+src.data.bones['LeftLeg'].length
    sc=(tgt.data.bones[T('LeftUpLeg')].length+tgt.data.bones[T('LeftLeg')].length)/leg_src
    angs=[]
    for f in range(s0,min(s0+10,s1+1)):
        scene.frame_set(f); bpy.context.view_layer.update()
        d=src.pose.bones['LeftUpLeg'].head-src.pose.bones['RightUpLeg'].head
        angs.append(math.atan2(d.y,d.x))
    mean=math.atan2(sum(math.sin(a) for a in angs),sum(math.cos(a) for a in angs))
    c,sn=math.cos(-mean),math.sin(-mean)
    R=lambda v: Vector((c*v.x-sn*v.y,sn*v.x+c*v.y,v.z))
    scene.frame_set(s0); bpy.context.view_layer.update()
    ref=R(src.pose.bones['Hips'].head.copy())
    scene.frame_set(s1); bpy.context.view_layer.update()
    end=R(src.pose.bones['Hips'].head.copy())
    if tgt.animation_data: tgt.animation_data_clear()
    tgt.animation_data_create(); restore_approved()
    metrics={'frames':s1-s0+1,'duration':round((s1-s0)/30.0,3),'low':[],'knee_max':0,'knee_min':180}
    prev_x={}
    for of,sf in enumerate(range(s0,s1+1),start=1):
        scene.frame_set(sf); bpy.context.view_layer.update()
        P={n:R(src.pose.bones[n].head.copy()) for n in src.pose.bones.keys()}
        Tl={n:R(src.pose.bones[n].tail.copy()) for n in src.pose.bones.keys()}
        hipL=(P['LeftUpLeg']-P['RightUpLeg']).normalized()
        shL=(P['LeftArm']-P['RightArm']).normalized()
        up=(P['Neck']-P['Hips']).normalized()
        fwd=shL.cross(up).normalized()
        if fwd.length<0.5: fwd=Vector((0,-1,0))
        desired={}
        for tn in ORDER:
            if tn not in mask or tn not in SEG: continue
            a,b=SEG[tn]; Y=((P[b] if b else Tl[a])-P[a]).normalized()
            if tn=='Hips': Y=(Quaternion(hipL,math.radians(10.0))@Y).normalized()
            if tn.endswith('Shoulder'):
                sgn=1.0 if tn.startswith('Left') else -1.0
                fs,us=Y.dot(fwd),Y.dot(up)
                fc=max(-0.50,min(-0.02,-0.40+0.35*fs)); uc=max(-0.16,min(0.28,0.02+0.25*us))
                Y=(shL*sgn*0.82+fwd*fc+up*uc).normalized()
            # Anatomical fixed roll refs, measured from the clean UAL walk bake
            # on this rig: thigh/calf X=forward (Z=left), foot/toe X=right
            # (Z=up), hips/spine X=forward. The old min-dot ref choice switched
            # X between left/forward frame to frame: 80-157deg single-frame
            # leg twist flips (Johnathan's strafe/backpedal warping).
            if tn.endswith('Shoulder'):
                Z=(up-Y*up.dot(up)).normalized(); X=Y.cross(Z)
            else:
                if tn.endswith(('Foot','ToeBase')): xref=-hipL
                else: xref=fwd
                X=(xref-Y*xref.dot(Y))
                if X.length<0.25:  # segment near-parallel to ref: keep continuity
                    px=prev_x.get(tn,Vector((0,0,1)))
                    X=(px-Y*px.dot(Y))
                    if X.length<1e-6: X=Vector((0,0,1))-Y*Y.z
                X.normalize()
                if tn in prev_x and X.dot(prev_x[tn])<0: X=-X
                prev_x[tn]=X.copy(); Z=X.cross(Y)
            m=Matrix((X,Y,Z)).transposed()
            if tn in TORSO_CLIP_W:
                qa=APPROVED[T(tn)].to_quaternion(); qc=m.to_quaternion()
                if qa.dot(qc)<0: qc.negate()
                m=qa.slerp(qc,TORSO_CLIP_W[tn]).to_matrix()
            desired[tn]=m
        # pelvis: bob + damped travel, linear ramp removed for loop
        u=(of-1)/max(1,(s1-s0))
        d=(P['Hips']-ref)*sc; ramp=(end-ref)*sc*u
        d.x=(d.x-ramp.x)*travel_keep+ramp.x*0.0; d.y=(d.y-ramp.y)*travel_keep; d.z+=ground_offset
        for tn in ORDER:
            if tn not in desired: continue
            pb=tgt.pose.bones[T(tn)]; head=pb.head.copy()
            if tn=='Hips': head=tgt_head_rest[T('Hips')]+d
            pb.matrix=Matrix.Translation(head) @ desired[tn].to_4x4()
            bpy.context.view_layer.update()
        for tn in ORDER:
            if tn not in desired: continue
            pb=tgt.pose.bones[T(tn)]; pb.rotation_mode='QUATERNION'
            pb.keyframe_insert('rotation_quaternion',frame=of)
            if tn=='Hips': pb.keyframe_insert('location',frame=of)
        metrics['low'].append(min(min(tgt.pose.bones[T(f)].head.z,tgt.pose.bones[T(f)].tail.z) for f in ('LeftFoot','RightFoot','LeftToeBase','RightToeBase')))
        for s_ in ('Left','Right'):
            a=(tgt.pose.bones[T(s_+'Leg')].head-tgt.pose.bones[T(s_+'UpLeg')].head)
            b=(tgt.pose.bones[T(s_+'Foot')].head-tgt.pose.bones[T(s_+'Leg')].head)
            flex=math.degrees(a.angle(b)); metrics['knee_max']=max(metrics['knee_max'],flex); metrics['knee_min']=min(metrics['knee_min'],flex)
    new=tgt.animation_data.action; new.name=out_name; new.use_fake_user=True
    bpy.data.objects.remove(src,do_unlink=True)
    low=sorted(metrics.pop('low')); metrics['foot_p10']=round(low[int(len(low)*0.10)],4)
    metrics['knee_max']=round(metrics['knee_max'],1); metrics['knee_min']=round(metrics['knee_min'],1)
    return new,metrics

UAL_CLIPS=[
 (ual1,'Idle_Loop','ClipIdle',LOWER+TORSO),
 (ual1,'Walk_Loop','ClipWalk',LOWER+TORSO),
 (ual1,'Jog_Fwd_Loop','ClipJog',LOWER+TORSO),
 (ual1,'Sprint_Loop','ClipSprint',LOWER+TORSO),
 (ual1,'Crouch_Idle_Loop','ClipCrouchIdle',LOWER+TORSO),
 (ual1,'Crouch_Fwd_Loop','ClipCrouchWalk',LOWER+TORSO),
 (ual1,'Pistol_Idle_Loop','ClipPistolIdle',TORSO),
 (ual1,'Pistol_Aim_Neutral','ClipAim',TORSO+['RightArm','RightForeArm']),
 (ual1,'Pistol_Shoot','ClipShoot',TORSO+['RightArm','RightForeArm']),
 (ual1,'Pistol_Reload','ClipReload',TORSO+['RightArm','RightForeArm']),
 (ual2,'Melee_Hook','ClipMelee',LOWER+TORSO+['RightArm','RightForeArm']),
 (ual1,'Punch_Cross','ClipCross',TORSO+['RightArm','RightForeArm']),
]
report={}
for driver,src_name,out_name,mask in UAL_CLIPS:
    act,m=bake_ual(driver,src_name,out_name,mask)
    offset=max(-0.12,min(0.12,-m['foot_p10']+0.005)) if 'Hips' in mask else 0.0
    if abs(offset)>0.02:
        bpy.data.actions.remove(act); act,m=bake_ual(driver,src_name,out_name,mask,offset)
    m['ground_offset']=round(offset,4); report[out_name]=m; print('BAKED',out_name,m)
ACCAD_CLIPS=[
 ('Male2_B22_SideStepLeft.bvh','ClipStrafeL',LOWER+TORSO,2,74),
 ('Male2_B23_SideStepRight.bvh','ClipStrafeR',LOWER+TORSO,2,90),
 ('Male2_B5_WalkBackwards.bvh','ClipBackWalk',LOWER+TORSO,50,81),  # one gait cycle, pose-matched loop, 1.45 m travel
]
for fn,out_name,mask,s0,s1 in ACCAD_CLIPS:
    path=os.path.join(ROOT,'sources',fn)
    act,m=bake_accad(path,out_name,mask,s0,s1)
    offset=max(-0.12,min(0.12,-m['foot_p10']+0.005))
    if abs(offset)>0.02:
        bpy.data.actions.remove(act); act,m=bake_accad(path,out_name,mask,s0,s1,offset)
    m['ground_offset']=round(offset,4); report[out_name]=m; print('BAKED',out_name,m)

# keep only target + gun + baked/approved actions
keep_actions={'ApprovedGrip'}|{c[2] for c in UAL_CLIPS}|{c[1] for c in ACCAD_CLIPS}
for a in list(bpy.data.actions):
    if a.name not in keep_actions: bpy.data.actions.remove(a)
for o in list(bpy.data.objects):
    if o in (ual1,ual2): bpy.data.objects.remove(o,do_unlink=True)
restore_approved()
if tgt.animation_data: tgt.animation_data_clear()
tgt.animation_data_create()
for name in sorted(keep_actions):
    tr=tgt.animation_data.nla_tracks.new(); tr.name=name
    tr.strips.new(name,1,bpy.data.actions[name])
out=os.path.join(ROOT,'player_m4a1_clips.glb')
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',export_animations=True,export_nla_strips=True)
print('EXPORTED',out,os.path.getsize(out))
json.dump(report,open(os.path.join(ROOT,'retarget_report.json'),'w'),indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT,'player_m4a1_clips.blend'))
print('DONE')
