import bpy, math, os
from mathutils import Vector
OUT=os.path.expanduser('~/workspace/goals/wow-style-wardrobe-and-outfit-panel/hidden_files/undead3d')
REN=os.path.join(OUT,'renders'); os.makedirs(REN,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(name,color,rough=0.95,metal=0.0,emit=None,es=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*color,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if emit: b.inputs['Emission Color'].default_value=(*emit,1); b.inputs['Emission Strength'].default_value=es
    return m
SKIN=mat('MAT_ForsakenSkin',(0.27,0.31,0.31))
SKIN_D=mat('MAT_ForsakenSkinDark',(0.15,0.18,0.17))
BONE=mat('MAT_Bone',(0.60,0.55,0.41),0.85)
EYE=mat('MAT_EyeGlow',(0.2,0.15,0.02),0.4,emit=(1.0,0.75,0.15),es=1.6)
COAT=mat('MAT_CoatNavy',(0.012,0.025,0.07),0.85)
COAT_D=mat('MAT_CoatDark',(0.008,0.014,0.04),0.9)
PANTS=mat('MAT_PantsBlack',(0.025,0.025,0.03),0.9)
SHOE=mat('MAT_ShoeBlack',(0.02,0.02,0.025),0.65)
SOLE=mat('MAT_ShoeSole',(0.08,0.08,0.09),0.8)
METAL=mat('MAT_Zipper',(0.15,0.16,0.18),0.5,metal=0.6)
def finish(o,material=None,smooth=True):
    if material: o.data.materials.append(material)
    if smooth:
        for p in o.data.polygons: p.use_smooth=True
    return o
def sphere(name,loc,scale,material,seg=28,rings=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=rings,location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); return finish(o,material)
def limb(name,a,b,r1,r2,material,verts=14):
    a=Vector(a); b=Vector(b); mid=(a+b)/2; d=b-a
    bpy.ops.mesh.primitive_cone_add(vertices=verts,radius1=r1,radius2=r2,depth=d.length,location=mid)
    o=bpy.context.object; o.name=name; o.rotation_mode='QUATERNION'
    o.rotation_quaternion=Vector((0,0,1)).rotation_difference(d.normalized()); return finish(o,material)
def torus(name,loc,major,minor,scale,material,rot=(0,0,0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major,minor_radius=minor,major_segments=36,minor_segments=8,location=loc,rotation=rot)
    o=bpy.context.object; o.name=name; o.scale=scale; return finish(o,material)
def box(name,loc,scale,material,rot=(0,0,0),bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc,rotation=rot)
    o=bpy.context.object; o.name=name; o.scale=scale
    if bevel>0:
        mod=o.modifiers.new('bev','BEVEL'); mod.width=bevel; mod.segments=3; bpy.ops.object.modifier_apply(modifier=mod.name)
    return finish(o,material,smooth=False)
def tube(name,pts,radii,material,seg=28):
    # smooth continuous tube through pts [(x,y,z)...] with elliptical radii [(rx,ry)...]
    verts=[]; faces=[]
    P=[Vector(p) for p in pts]
    for i,p in enumerate(P):
        if i==0: tang=(P[1]-P[0]).normalized()
        elif i==len(P)-1: tang=(P[-1]-P[-2]).normalized()
        else: tang=(P[i+1]-P[i-1]).normalized()
        up=Vector((0,0,1)) if abs(tang.z)<0.9 else Vector((0,1,0))
        n1=tang.cross(up).normalized(); n2=tang.cross(n1).normalized()
        rx,ry=radii[i]
        for j in range(seg):
            a=2*math.pi*j/seg
            v=p+n1*(math.cos(a)*rx)+n2*(math.sin(a)*ry)
            verts.append(tuple(v))
    for i in range(len(P)-1):
        for j in range(seg):
            a=i*seg+j; b=i*seg+(j+1)%seg; c=(i+1)*seg+(j+1)%seg; d=(i+1)*seg+j
            faces.append((a,b,c,d))
    # caps
    c0=len(verts); verts.append(tuple(P[0])); c1=len(verts); verts.append(tuple(P[-1]))
    for j in range(seg):
        faces.append((c0,(j+1)%seg,j))
        base=(len(P)-1)*seg; faces.append((c1,base+j,base+(j+1)%seg))
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    # smooth via subdivision for organic surface
    mod=o.modifiers.new('sub','SUBSURF'); mod.levels=1; mod.render_levels=1
    bpy.context.view_layer.objects.active=o; bpy.ops.object.modifier_apply(modifier=mod.name)
    return finish(o,material)

# ===== Forsaken v6: continuous smooth body, human anatomy =====
# torso: one smooth tube pelvis->neck along hunched spine
tube('SM_Forsaken_Torso',
 [(0,0.04,0.88),(0,0.03,0.97),(0,-0.01,1.07),(0,-0.05,1.17),(0,-0.09,1.27),(0,-0.13,1.36),(0,-0.16,1.43),(0,-0.19,1.49)],
 [(0.13,0.09),(0.15,0.095),(0.115,0.075),(0.145,0.085),(0.17,0.09),(0.185,0.088),(0.175,0.08),(0.07,0.06)],SKIN)
# subtle pecs (mostly embedded, slight relief)
for s in (-1,1):
    sphere(f'SM_Forsaken_Pec{s}',(0.082*s,-0.175,1.345),(0.07,0.028,0.05),SKIN)
    sphere(f'SM_Forsaken_Shoulder{s}',(0.205*s,-0.16,1.40),(0.055,0.05,0.06),SKIN)
    sphere(f'SM_Forsaken_ShoulderBone{s}',(0.215*s,-0.15,1.44),(0.032,0.03,0.03),BONE,seg=16,rings=12)
    limb(f'SM_Forsaken_ShoulderSpike{s}',(0.215*s,-0.14,1.46),(0.225*s,-0.13,1.53),0.013,0.002,BONE,verts=8)
# ribs: thin arcs hugging torso front/sides
for i,z in enumerate([1.20,1.26,1.32]):
    torus(f'SM_Forsaken_Rib{i}',(0,-0.075-(z-1.20)*0.3,z),0.155-i*0.004,0.007,(1.0,0.58,1.0),BONE,rot=(math.radians(14),0,0))
# spine vertebrae along back (inside coat depth)
for i in range(7):
    t=i/6; z=1.44-t*0.44; y=0.028-t*0.02
    sphere(f'SM_Forsaken_Vertebra{i}',(0,y,z),(0.022,0.02,0.018),BONE,seg=12,rings=8)
# neck + head
tube('SM_Forsaken_Neck',[(0,-0.18,1.46),(0,-0.24,1.52),(0,-0.28,1.56)],[(0.05,0.045),(0.042,0.04),(0.04,0.038)],SKIN_D,seg=20)
sphere('SM_Forsaken_Cranium',(0,-0.28,1.62),(0.088,0.105,0.125),SKIN)
sphere('SM_Forsaken_Face',(0,-0.34,1.58),(0.072,0.06,0.085),SKIN)
sphere('SM_Forsaken_Jaw',(0,-0.36,1.505),(0.058,0.05,0.038),SKIN_D)
sphere('SM_Forsaken_Chin',(0,-0.385,1.49),(0.03,0.026,0.022),SKIN_D)
sphere('SM_Forsaken_Brow',(0,-0.39,1.625),(0.078,0.018,0.024),SKIN_D)
limb('SM_Forsaken_Nose',(0,-0.405,1.60),(0,-0.435,1.565),0.013,0.007,SKIN_D,verts=8)
for s in (-1,1):
    sphere(f'SM_Forsaken_EyeSocket{s}',(0.037*s,-0.395,1.595),(0.021,0.013,0.019),SKIN_D,seg=14,rings=10)
    sphere(f'SM_Forsaken_Eye{s}',(0.037*s,-0.407,1.595),(0.013,0.009,0.013),EYE,seg=12,rings=8)
    sphere(f'SM_Forsaken_Cheekbone{s}',(0.07*s,-0.375,1.565),(0.024,0.018,0.028),SKIN,seg=14,rings=10)
    limb(f'SM_Forsaken_Ear{s}',(0.075*s,-0.30,1.62),(0.155*s,-0.27,1.68),0.019,0.002,SKIN_D,verts=8)
for i,dx in enumerate([-0.028,-0.014,0,0.014,0.028]):
    limb(f'SM_Forsaken_Tooth{i}',(dx,-0.405,1.525),(dx,-0.41,1.50),0.0045,0.001,BONE,verts=6)

def arm(s):
    tag='L' if s<0 else 'R'
    sh=(0.215*s,-0.16,1.40); el=(0.27*s,-0.09,1.05); wr=(0.245*s,-0.17,0.74)
    tube(f'SM_Forsaken_Arm{tag}',
      [sh,(0.25*s,-0.13,1.24),el,(0.26*s,-0.13,0.90),wr],
      [(0.052,0.05),(0.046,0.044),(0.033,0.032),(0.034,0.032),(0.02,0.019)],SKIN,seg=22)
    sphere(f'SM_Forsaken_ElbowBone{tag}',el,(0.036,0.036,0.036),BONE,seg=14,rings=10)
    sphere(f'SM_Forsaken_Palm{tag}',(wr[0],wr[1]-0.01,wr[2]-0.05),(0.046,0.024,0.06),SKIN_D)
    for i,dx in enumerate([-0.032,-0.011,0.011,0.032]):
        base=(wr[0]+dx,wr[1]-0.02,wr[2]-0.10); mid=(wr[0]+dx*1.5,wr[1]-0.055,wr[2]-0.185); tip=(wr[0]+dx*1.6,wr[1]-0.10,wr[2]-0.23)
        limb(f'SM_Forsaken_Finger{tag}{i}a',base,mid,0.0095,0.0065,BONE,verts=8)
        limb(f'SM_Forsaken_Finger{tag}{i}b',mid,tip,0.0065,0.0015,BONE,verts=8)
    limb(f'SM_Forsaken_Thumb{tag}',(wr[0]-0.045*s,wr[1]-0.02,wr[2]-0.06),(wr[0]-0.07*s,wr[1]-0.07,wr[2]-0.13),0.0085,0.002,BONE,verts=8)

def leg(s):
    tag='L' if s<0 else 'R'
    hip=(0.09*s,0.03,0.94); knee=(0.12*s,-0.02,0.54); ank=(0.11*s,0.0,0.14)
    tube(f'SM_Forsaken_Leg{tag}',
      [hip,(0.105*s,0.0,0.74),knee,(0.115*s,0.01,0.34),ank],
      [(0.068,0.062),(0.062,0.056),(0.042,0.04),(0.04,0.038),(0.022,0.02)],SKIN,seg=22)
    sphere(f'SM_Forsaken_KneeBone{tag}',knee,(0.04,0.04,0.04),BONE,seg=14,rings=10)
    sphere(f'SM_Forsaken_Heel{tag}',(ank[0],0.035,0.06),(0.038,0.042,0.033),BONE,seg=14,rings=10)
    limb(f'SM_Forsaken_FootBone{tag}',ank,(ank[0],-0.03,0.05),0.022,0.018,BONE)
    for i,dx in enumerate([-0.027,-0.009,0.009,0.027]):
        limb(f'SM_Forsaken_Toe{tag}{i}',(ank[0]+dx,-0.02,0.05),(ank[0]+dx*1.35,-0.14,0.032),0.0095,0.003,BONE,verts=8)
arm(-1); arm(1); leg(-1); leg(1)

# garments fitted to smooth body
tube('SM_Garment_Coat_Body',
 [(0,0.0,0.90),(0,-0.02,1.02),(0,-0.05,1.14),(0,-0.08,1.26),(0,-0.11,1.37),(0,-0.14,1.46),(0,-0.155,1.50)],
 [(0.175,0.125),(0.165,0.115),(0.175,0.12),(0.195,0.125),(0.21,0.125),(0.20,0.11),(0.185,0.10)],COAT,seg=30)
for i,z in enumerate([1.02,1.15,1.28,1.40]):
    torus(f'SM_Garment_Coat_Quilt{i}',(0,-0.03-(z-1.02)*0.28,z),0.185+i*0.004,0.006,(1.0,0.66,1.0),COAT_D,rot=(math.radians(12),0,0))
torus('SM_Garment_Coat_Collar',(0,-0.20,1.51),0.095,0.022,(1.0,0.75,1.0),COAT_D,rot=(math.radians(22),0,0))
box('SM_Garment_Coat_Zipper',(0,-0.205,1.19),(0.007,0.005,0.28),METAL,rot=(math.radians(12),0,0))
for s,tag in ((-1,'L'),(1,'R')):
    tube(f'SM_Garment_Coat_Sleeve{tag}',
      [(0.22*s,-0.16,1.40),(0.255*s,-0.13,1.24),(0.275*s,-0.09,1.05),(0.26*s,-0.13,0.90),(0.25*s,-0.17,0.77)],
      [(0.06,0.058),(0.054,0.052),(0.042,0.04),(0.04,0.038),(0.03,0.028)],COAT,seg=20)
tube('SM_Garment_Pants_Waist',[(0,0.03,0.90),(0,0.03,1.02)],[(0.165,0.115),(0.16,0.11)],PANTS,seg=26)
for s,tag in ((-1,'L'),(1,'R')):
    tube(f'SM_Garment_Pants_Leg{tag}',
      [(0.09*s,0.03,0.94),(0.105*s,0.0,0.74),(0.12*s,-0.02,0.54),(0.115*s,0.01,0.34),(0.11*s,0.0,0.16)],
      [(0.078,0.07),(0.072,0.064),(0.052,0.048),(0.048,0.044),(0.034,0.03)],PANTS,seg=20)
def shoe(s,tag):
    x=0.11*s
    box(f'SM_Garment_Shoe{tag}_Sole',(x,-0.045,0.025),(0.062,0.145,0.022),SOLE,bevel=0.012)
    sphere(f'SM_Garment_Shoe{tag}_Toe',(x,-0.15,0.06),(0.058,0.06,0.042),SHOE)
    box(f'SM_Garment_Shoe{tag}_Upper',(x,-0.03,0.075),(0.05,0.09,0.04),SHOE,bevel=0.015)
    box(f'SM_Garment_Shoe{tag}_Heel',(x,0.06,0.06),(0.048,0.035,0.045),SHOE,bevel=0.012)
    box(f'SM_Garment_Shoe{tag}_Tongue',(x,-0.045,0.115),(0.028,0.045,0.012),SHOE,rot=(math.radians(-20),0,0),bevel=0.006)
    for i in range(3):
        y=-0.085+i*0.03; z=0.105+i*0.008
        limb(f'SM_Garment_Shoe{tag}_Lace{i}',(x-0.03,y,z),(x+0.03,y,z),0.004,0.004,SOLE,verts=6)
shoe(-1,'L'); shoe(1,'R')

scene=bpy.context.scene
scene.render.engine='CYCLES'; scene.cycles.samples=32; scene.cycles.use_denoising=True
scene.render.resolution_x=384; scene.render.resolution_y=576
world=bpy.data.worlds.new('W'); scene.world=world; world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(0.04,0.06,0.05,1)
world.node_tree.nodes['Background'].inputs[1].default_value=0.5
def light(name,loc,energy,color=(1,1,1)):
    ld=bpy.data.lights.new(name,'AREA'); ld.energy=energy; ld.color=color; ld.shape='DISK'; ld.size=2.0
    lo=bpy.data.objects.new(name,ld); lo.location=loc; scene.collection.objects.link(lo)
    lo.rotation_euler=(Vector((0,0,0.95))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
light('Key',(-2.5,-3.5,3.0),500); light('Rim',(2.5,2.5,2.5),450,(0.6,0.9,0.7)); light('Fill',(2.0,-2.0,1.2),200)
cam_data=bpy.data.cameras.new('Cam'); cam_data.type='ORTHO'; cam_data.ortho_scale=2.15
cam=bpy.data.objects.new('Cam',cam_data); scene.collection.objects.link(cam); scene.camera=cam
for name,loc in {'front':(0,-5,0.95),'side':(5,0,0.95),'back':(0,5,0.95)}.items():
    cam.location=loc; cam.rotation_euler=(Vector((0,0,0.9))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=os.path.join(REN,f'v6_{name}.png'); bpy.ops.render.render(write_still=True)
for o in bpy.data.objects:
    if o.name.startswith('SM_Garment'): o.hide_render=True
for name,loc in {'bare_front':(0,-5,0.95),'bare_side':(5,0,0.95)}.items():
    cam.location=loc; cam.rotation_euler=(Vector((0,0,0.9))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=os.path.join(REN,f'v6_{name}.png'); bpy.ops.render.render(write_still=True)
for o in bpy.data.objects: o.hide_render=False
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
    if o.type=='MESH': o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,'forsaken_v6.glb'),export_format='GLB',use_selection=True,export_apply=True)
print('DONE objects=',len([o for o in bpy.data.objects if o.type=="MESH"]),'polys=',sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'))
