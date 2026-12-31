"""Photographic utilities for new scenes. All dimensions in metres."""
from math import pi, sin, cos, radians, sqrt, tau
import os, sys
import bpy
import numpy as np
from mathutils import Vector, Quaternion, Matrix
from shapes import material as mat, col, vec, geom, setco, grid, unit, blank, smooth, tube, ball, thick, setv, mix
from scenery import Parts, wood, luminous, paint, excise
from location import camera, point_camera, release_cameras
from joints import xr, yr, zr
from studio import lamp
from score import LENGTH, BOUNDS


def ease(t, a=0., b=1.):
    x=max(0.,min(1.,(t-a)/(b-a)))
    return x*x*(3-2*x)


def lerp(a,b,t):
    return np.asarray(a)*(1.-t) + np.asarray(b)*t


def setup(shot, world=(.165,.248,.53), exposure=-.25):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.name='KQ '+shot
    s.render.engine='CYCLES'
    s.world=bpy.data.worlds.new('Air')
    s.world.use_nodes=True
    s.world.node_tree.nodes['Background'].inputs[0].default_value=(*world,1)
    s.render.fps=25
    s.frame_start=1
    s.frame_end=LENGTH[shot]
    s.render.image_settings.color_mode='RGB'
    s.render.image_settings.color_depth='8'
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.compression=12
    s.render.resolution_percentage=100
    s.render.use_persistent_data=True
    s.cycles.max_bounces=5
    s.cycles.diffuse_bounces=2
    s.cycles.glossy_bounces=3
    s.cycles.transparent_max_bounces=8
    s.cycles.transmission_bounces=4
    s.cycles.use_adaptive_sampling=False
    s.cycles.use_denoising=False
    s.cycles.seed=804
    s.cycles.sample_clamp_indirect=4.2
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=exposure
    s['glow']=1.12
    return s,camera(s,'Quest | '+shot)


def lit(name,color,gain=1.0,paint=False):
    m=luminous(name,color,gain,paint)
    m.cycles.emission_sampling='NONE'
    return m


def em(m,v):
    m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=v


def label(words,finish,loc,height,angle=0,tilt=pi/2,parent=None,spacing=1,vertical=False,serif=False):
    family='NotoSerifCJK' if serif else 'NotoSansCJK'
    key=family+'-Bold.ttc'
    face=bpy.data.fonts.get(key)
    if face is None:
        face=bpy.data.fonts.load(os.path.join(os.environ.get('KANPAI_FONTS','/usr/share/fonts/opentype/noto'),key))
        face.name=key
    txt=bpy.data.curves.new('Ink '+words,'FONT')
    txt.font=face
    txt.align_x=txt.align_y='CENTER'
    txt.body='\n'.join(words) if vertical else words
    txt.resolution_u=3
    txt.space_line=spacing
    txt.size=height
    txt.materials.append(finish)
    o=bpy.data.objects.new(words,txt)
    bpy.context.scene.collection.objects.link(o)
    o.parent=parent
    o.location=loc
    o.rotation_euler=(tilt,0,angle)
    return o


def surface(name,color,rough,metal=0,coat=.1,scale=7,amp=.0006,strength=.18,distort=.23):
    m=mat(name,color,rough,.34,metal=metal,coat=coat)
    tr=m.node_tree
    n=tr.nodes.new
    link=tr.links.new
    u=n('ShaderNodeTexCoord')
    f=n('ShaderNodeTexNoise')
    setv(f,Scale=scale,Roughness=.62,Detail=3.,Distortion=distort)
    link(u.outputs['Object'],f.inputs['Vector'])
    norm=n('ShaderNodeBump')
    setv(norm,Strength=strength,Distance=amp)
    link(f.outputs[0],norm.inputs['Height'])
    bs=tr.nodes['Principled BSDF']
    link(norm.outputs[0],bs.inputs['Normal'])
    ramp=n('ShaderNodeMapRange')
    setv(ramp,From_Min=.28,From_Max=.69,To_Min=rough*.45,To_Max=rough*1.56)
    link(f.outputs[0],ramp.inputs['Value'])
    link(ramp.outputs[0],bs.inputs['Roughness'])
    return m


def dot(s,name,loc,power,radius=.15,rgb=(1,.32,.066)):
    d=bpy.data.lights.new(name,'POINT')
    d.color=rgb
    d.energy=power
    d.shadow_soft_size=radius
    node=bpy.data.objects.new(name,d)
    s.collection.objects.link(node)
    node.location=loc
    return d


def snow(seed,bounds,count=2700,speed=1.,tint='d6e6ff'):
    rng=np.random.default_rng(seed)
    flakes=lit('Wind • ice',tint,1.84,True)
    out=[]
    for layer in range(6):
        p=Parts()
        for x,y,z in rng.uniform(*bounds,(count//6,3)):
            r=rng.uniform(.002,.012)
            a=rng.uniform(.35,1.9)
            p.oval(flakes,(x,y,z),[r*.8,r,r*1.18],5,4,color=(a,a,a))
        o=p.bake('Snow | drift')[0]
        o.visible_shadow=o.visible_diffuse=False
        out.append((o,rng.uniform(.37,.99)*speed,rng.uniform(-.42,.05),rng.uniform(0,tau)))
    def fall(sec):
        for o,rate,vel,phase in out:
            o.location=(vel*sec+.116*sin(2.2*sec+phase),.17*sin(sec*1.6+phase),-rate*sec+.044*sin(2.16*sec+phase))
    return fall


def memories(s):
    """Mix an old silver print in scene-linear light, before AgX on CPU and GPU."""
    import light
    base=light.glow
    def grade(rgb,exposure,amount):
        rgb=base(rgb,exposure,amount)
        mix=float(s.get('print_tone',0.))
        if mix<.001:return rgb
        # Retain the brightest halation and very deep shadows in the print.
        y=.2126*rgb[...,0]+.7152*rgb[...,1]+.0722*rgb[...,2]
        v=.018+.812*np.maximum(0.,y)**.891
        return rgb*(1.-mix)+v[...,None]*(np.array([1.302,.961,.624],dtype='f')*mix)
    light.glow=grade
    s['print_tone']=.74


def spectacles(a):
    names=('Wire rim','Acetate rim','Lens','Acetate end piece','Hinge and temple','Silicone pad','Rivet','Bridge')
    return [o for o in a.rig.children_recursive if o.name.startswith(names)]


def turn_cuff(a,weight,distance=.0372):
    """Compress the lower sleeve, its lining, cuff, seam and buttons in rest space.

    Adjacent rings bunch into three folds. The animated shape is applied
    before armature deformation and the two-layer simulation displacements.
    """
    from performer import keys
    w=a.take.rest['Wrist.L'][0]
    e=a.take.rest['Forearm.L'][0]
    f=unit(w-e)
    found=[]
    for ob in a.rig.children_recursive:
        if ob.type!='MESH' or ob.hide_render:continue
        # A set-in sleeve already has a shoulder key. It must travel with
        # the seam and buttons when the character pulls up that same cuff.
        shapes=ob.data.shape_keys
        panel=ob.name.startswith(('Set sleeve.L','Lining | Set sleeve.L'))
        if shapes and not panel:continue
        if ob.name.startswith(('Arm','Nail','Form','Skin','Body')):continue
        verts=ob.data.vertices
        if not verts:continue
        v=np.empty((len(verts),3),'f')
        verts.foreach_get('co',v.ravel())
        along=(w-v)@f
        d=v-w+along[:,None]*f
        r=np.linalg.norm(d,axis=1)
        influence=smooth((.195-along)/.117)*smooth((.116-r)/.027)*smooth((along+.039)/.022)
        if np.max(influence)<.012:continue
        # The jacket is separate from the hand. Exclude the shirt fronts
        # and trouser panels which can lie near the wrist in the bind pose.
        if not ob.name.startswith(('Set sleeve','Sleeve hem','Barrel cuff','Shirt sleeve','Lining | Set sleeve',
                                   'Hem','Shirt edge','Working','Cuff','Kissing button','Button','Seam','Welt','Crown','Hole')):continue
        wave=np.sin(192.*along+.713*np.sin(d[:,0]*42.))
        gather=smooth((along-.035)/.045)*influence
        fold=gather*(.0049+.0041*wave)
        pushed=v+unit(d)*fold[:,None]-f*(distance*influence-.0021*gather*wave)[:,None]
        if not shapes:
            ob.shape_key_add(name='Cuff at rest',from_mix=False)
        elif not shapes.use_relative or 'Gather' in shapes.key_blocks:
            raise ValueError(('Expected a free relative sleeve key',ob.name))
        key=ob.shape_key_add(name='Gather',from_mix=False)
        key.relative_key=ob.data.shape_keys.reference_key
        key.data.foreach_set('co',np.asarray(pushed,'f').ravel())
        keys(ob.data.shape_keys,'value',weight,'Working sleeves',key)
        found.append(ob.name)
    print('SLEEVES',found,flush=True)
    # Lightweight previews can omit the simulated lining.
    labels=['Set sleeve.L','Sleeve hem.L','Barrel cuff.L']
    if any(ob.name.startswith('Lining | Set sleeve.L') and not ob.hide_render for ob in a.rig.children_recursive):
        labels.append('Lining | Set sleeve.L')
    for label in labels:
        if sum(n.startswith(label) for n in found)!=1:
            raise ValueError(('Missing or duplicated left sleeve part',label))
