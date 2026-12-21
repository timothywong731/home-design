"""Resting cats for the walkthrough. Blender 5.1 -b --factory-startup -P blender/cats.py
Sculpt coordinates in mm, Y up, +Z towards the nose. The viewer articulates the parts.
"""
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix
from numpy import abs, sin

bpy.ops.wm.read_factory_settings(use_empty=True)
root = Path(__file__).resolve().parents[1]
rng = np.random.default_rng(73)
material = bpy.data.materials.new('Coat')
material.use_nodes = True
nodes = material.node_tree.nodes
material.node_tree.links.new(nodes.new('ShaderNodeVertexColor').outputs[0], nodes.get('Principled BSDF').inputs[0])


def sculpt(name, forms, voxel, smooth):
    bm = bmesh.new()
    for x, y, z, w, h, d, angle in forms:
        m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(angle, 4, 'Y') @ Matrix.Diagonal((w, h, d, 1))
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=1, matrix=m)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    mesh.remesh_voxel_size = voxel
    assert bpy.ops.object.voxel_remesh() == {'FINISHED'}
    bm.clear()
    bm.from_mesh(mesh)
    for i in range(smooth):
        bmesh.ops.smooth_vert(bm, verts=bm.verts[:], factor=.86, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(mesh)
    bm.free()
    return obj


def paint(obj, coat):
    mesh = obj.data
    p = np.empty(3 * len(mesh.vertices), dtype='f')
    mesh.vertices.foreach_get('co', p)
    x, y, z = p.reshape(-1, 3).T
    colour = coat(x, y, z)
    mesh.vertices.foreach_set('co', p)
    colour *= rng.normal(1, .14, (len(x), 1))
    attr = mesh.color_attributes.new(name='Coat', type='BYTE_COLOR', domain='POINT')
    attr.data.foreach_set('color', np.column_stack((colour, np.ones_like(x))).astype('f').ravel())
    mesh.color_attributes.active_color = attr
    mesh.materials.append(material)
    mesh.polygons.foreach_set('use_smooth', np.ones(len(mesh.polygons), dtype=bool))
    mesh.transform(Matrix.Rotation(np.pi/2, 4, 'X') @ Matrix.Scale(.001, 4))
    mesh.update()
    assert not mesh.validate() and np.isfinite(p).all()
    print(obj.name, sum(len(f.vertices)-2 for f in mesh.polygons), 'triangles')


def mix(a, b, t):
    return np.array(a) + (np.array(b)-a)*np.clip(t, 0, 1)[:, None]


# Linear reflectance. Keep variation in the black coat for the grazing highlights.
ink, white = [.011, .011, .014], [.82, .84, .86]
umber, oat = [.175, .155, .127], [.62, .56, .46]


def body(x, y, z):
    y[:] = np.maximum(-6, y)
    ripple = 2*sin(.14*x + .08*z) + 2*sin(.22*y + .1*x) + 1.2*sin(.45*z-.3*x)
    if tux:
        # White shoulder and two irregular white bars below the saddle.
        band = 55*np.exp(-((z+88+.06*x)/12)**2) + 27*np.exp(-((z+148-.21*x)/13)**2)
        saddle = y - 24 - .32*z + 11*sin(.043*z+.012*x) - band + ripple
        c = mix(white, ink, np.minimum(saddle, 76-z+.24*x+8*sin(x*.13)+ripple)/6)
    else:
        # Broken mackerel bands fan out from the dorsal stripe and turn around the haunches.
        phase = .189*z - .022*y + 1.9*sin(.027*x+.019*y) + .52*sin(.085*z+.016*y)
        stripe = sin(phase+.11*ripple) + .39*sin(.062*y+.083*z) + .32*sin(.12*x+.006*z)
        bib = sin(.20*y+.024*x+.12*ripple+1.3*sin(.05*x)) + .38*sin(.043*x+.07*z)
        leg = np.minimum((z-45)/20, (52-y)/10)
        stripe = np.where((z > 56) & (y > 54), bib, stripe)
        c = mix([.145,.135,.124], ink, (stripe+.38)*1.35)
        c = mix(c, ink, np.minimum((y-110)/45, 1.4-abs(x-27)/26))
        c = mix(c, [.036,.030,.026], np.minimum(leg, (z-144)/40))
    # Occlusion at the cushion, beneath the chin and between folded limbs.
    chin = np.exp(-((x+25)/62)**2-((z-118)/62)**2)
    toes = np.maximum(0, np.cos((x+28)*np.pi/5.5))*np.clip((z-146)/23,0,1)
    return c * ((.15+.85*np.clip(y/52, 0, 1))*(1-.78*chin*np.clip((y-28)/45,0,1))*(1-.52*toes))[:, None]


def trace(x, y, *paths):
    """Signed distance to a set of tapered brush strokes (x, y, radius)."""
    field = np.full_like(x, -100.)
    for path in paths:
        for (ax, ay, r), (bx, by, end) in zip(path, path[1:]):
            dx, dy = bx-ax, by-ay
            t = np.clip(((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy), 0, 1)
            field = np.maximum(field, r+t*(end-r)-np.hypot(x-ax-t*dx, y-ay-t*dy))
    return field


def face(x, y, z):
    x *= 1 - .27*np.clip((-y-15)/31, 0, 1)
    u = abs(x)
    a = u-23
    h = y-4-.24*a
    orbit = (a/12.6)**2 + (h/8.7)**2
    # Bed for the cornea, with an upper brow, cheekbone and inner tear duct.
    rim = 46-.43*a-.009*a*a
    weight = np.clip(2.3-orbit*.71,0,1)*np.clip((z-17)/14,0,1)
    z += (rim-4*np.exp(-orbit*1.6)-z)*weight
    z += 2.1*np.exp(-((h-12)/5)**2-(a/15)**2)*np.clip(z/32,0,1)
    r = sin(x*.37+y*.3)+sin(z*.61+x*.22)+.65*sin(y*.78+x*.51)
    front = np.clip((z-9)/17,0,1)
    if tux:
        # Trace of Cameron's blaze, eye patches, nose and chin on the 552 px portrait.
        px, py = 244+3.1*x, 299-3.14*y-.07*x
        blaze = trace(px,py,[(230,181,0),(265,228,14),(304,266,34),(335,298,38),(329,335,68)])
        bridge = trace(px,py,[(209,209,31),(236,282,37),(217,349,26),(188,365,13)],
                       [(217,354,10),(227,387,15),(204,395,8)],[(243,294,21),(261,349,19)])
        chin = trace(px,py,[(180,449,2),(214,453,20),(260,454,15),(290,445,3)])
        mask = np.minimum(318-py+.2*abs(px-244)+10*sin(.063*px),-blaze)
        field = np.maximum.reduce([mask,bridge,chin,(1.16-orbit)*32])
        c = mix(white,ink,(field+2.5*r+2)/4)
        c = mix(mix(white,ink,(y+24)/7),c,front)
    else:
        base = mix(umber, [.27,.235,.18], (y+20)/35)
        c = mix(base, ink, (sin(.27*y+.057*z+.33*r)+.15)*1.2)
        # Tabby M, dark eye trails, two broken cheek bands and pale whisker pads.
        c = mix(c, base, front)
        # Mitchell's brow, eye trails and cheek bands traced at 517 x 690.
        px,py = 152+1.48*x, 227-1.72*y-.07*x
        bars = trace(px,py,
            [(124,151,5),(126,170,6),(121,188,4),(123,203,2)],
            [(148,143,6),(140,172,4),(133,193,5),(134,204,2)],
            [(153,152,5),(154,176,2),(151,190,4),(153,212,1)],
            [(162,149,5),(164,173,3),(171,193,5),(169,205,2)],
            [(178,146,6),(176,169,5),(183,188,4),(181,205,1)],
            [(97,213,3),(89,215,5),(76,228,4),(71,247,1)],
            [(201,208,3),(215,211,5),(230,229,4),(239,243,1)],
            [(82,239,1),(97,251,5),(113,255,4),(123,253,1)],
            [(224,229,2),(210,242,5),(191,248,4),(181,246,1)],
            [(79,257,1),(105,264,3),(119,264,1)],[(226,248,1),(205,256,4),(187,258,1)])
        c = mix(c, ink, (bars+1.3*r+1.8)/3*np.clip((z+19)/20,0,1))
        c = mix(c, oat, np.maximum((1.94-orbit)*1.3, np.minimum((-y-12)/11, (z-31)/20))*front)
        c = mix(c, [.265,.18,.115], np.minimum((12-u+r)/3,(y+19)/7)*front)
        c = mix(c, ink, (bars+1.3*r+1.8)/3*front)
        c = mix(c, ink, np.minimum((1.21-orbit)*4,front))
        c = mix(c, ink, np.minimum(2.5-abs(u-12+.09*y+.34*r),np.minimum(-y+3,y+19)/4)*front)
        freckles = sin(.96*y+.24*u+r*.35)+.48*sin(.95*u)
        c = mix(c, ink, np.minimum(freckles, np.minimum((u-7)/3, np.minimum((z-52)/5,(-y-16)/4))))
    # The groove between the whisker pads ends in the soft lower lip.
    lip = np.exp(-((y+37+.08*u)/1.7)**2-(u/19)**4)
    groove = np.exp(-(u/2.3)**2-((y+29)/8)**4)
    z -= (2.4*groove+1.6*lip)*np.clip((z-48)/9,0,1)
    c = mix(c, [.041,.026,.024], (lip+groove)*np.clip((z-47)/8,0,1))
    return c * ((.43+.57*np.clip((y+49)/32,0,1))*(1-.38*np.exp(-orbit*.63)))[:,None]


def pinna(x, y, z):
    hollow = np.clip(1-((x-.18*y)/np.maximum(6, 25-.28*y))**2-((y-19)/37)**2,0,1)
    inside = hollow*np.clip(z/4,0,1)
    z -= inside*19 + y*.23
    z += 3*sin(.25*y+.15*x)*inside*np.clip((21-y)/16,0,1)
    x += y*.075
    skin = mix([.064,.036,.032], [.51,.28,.225], (y-5)/40)
    edge = mix(ink if tux else [.067,.046,.036], white if tux else oat, inside*3)
    return mix(edge, skin, inside*3-.45)


def mouse_coat(x, y, z):
    # Taper the elongated rostrum and lower it to the floor.
    tip = np.clip((z-48)/34,0,1)
    x *= 1-.56*tip
    y -= tip*14
    c = mix([.51,.415,.32], [.125,.09,.06], (y-11+tip*10+.2*z)/22)
    eye = np.exp(-((z-55)/6)**2-((y-41)/6)**2)
    return c * ((.32+.68*np.clip(y/30,0,1))*(1-.8*eye))[:,None]


for name, tux in [('Mitchell', False), ('Cameron', True)]:
    forms = [(22,72,-87,98,94,110,-.32), (33,77,-7,86,89,127,.19),
             (-57,52,-84,70,68,84,-.52), (-78,23,-20,41,31,78,-.21),
             (-6,82,69,76,83,86,-.31), (-24,104 if tux else 124,90,64,64,62,-.21)]
    for s in [-1,1]:
        end = 169+s*11 if not tux else 133-s*10
        forms += [(s*52-5,30,95,32,37,70,-.26), (s*43-25,20,end-15,24,23,39,-.18)]
        for toe in [-1.5,-.5,.5,1.5]:
            forms.append((s*43-28+toe*11,13,end+15-5*abs(toe),8,16,20,-.13))
    paint(sculpt(name+'Body',forms,3.8,7),body)
    forms = [(0,6,-3,60,53,57,0), (0,-31,27,36,21,31,0), (0,-42,43,21,12,21,0),
             (0,-8,48,14,27,18,0), (0,-18,59,12,11,12,0)]
    for s in [-1,1]:
        forms += [(s*28,-8,10,35,34,35,0), (s*13,-28,51,18,15,18,0),
                  (s*24,16,26,25,17,23,s*.34)]
    paint(sculpt(name+'Head',forms,1.52,12),face)
    ear = sculpt(name+'Ear', [(0,0,0,31,24,16,0), (3,17,0,24,26,13,0),
                              (8,34,0,16,22,10,0), (13,47,0,9,12,7,0)],1.75,7)
    paint(ear,pinna)

forms = [(0,35,-30,35,34,53,0), (0,32,5,31,30,48,0), (0,35,39,24,24,29,0),
         (0,34,57,19,17,20,0), (0,33,68,13,12,15,0)]
for s in [-1,1]:
    forms += [(s*21,20,-38,14,18,23,0), (s*15,15,30,9,14,14,0)]
paint(sculpt('MouseBody', forms, 1.55, 10), mouse_coat)
forms = [(0,0,14,21,20,54,0), (0,0,-25,24,18,21,0)]
for toe in [-1.5,-.5,.5,1.5]:
    forms.append((toe*11,0,-43+abs(toe)*6,8,14,18,0))
paint(sculpt('Forepaw',forms,1.55,6),lambda x,y,z: mix([.52,.49,.46],white,(y+10)/20))

bpy.ops.wm.save_as_mainfile(filepath=str(root/'build/cats.blend'))
out = root/'docs/assets/cats.glb'
assert bpy.ops.export_scene.gltf(filepath=str(out), export_materials='NONE', export_vertex_color='ACTIVE',
                                 export_animations=False) == {'FINISHED'}
assert out.stat().st_size > 10000
print('CATS OK')
