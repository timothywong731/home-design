"""South-facing roof options. Run in Blender on the existing house, see spec/roof.md."""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/roof'
WIDTH, HEIGHT, THICKNESS = 1.961, 1.134, .030
TILT = math.radians(20)
C, S = math.cos(TILT), math.sin(TILT)
DEPTH = HEIGHT*C + THICKNESS*S
# South and east coordinates, measured from (0, front edge of rear_flat).
ROWS = {
    'capacity': [(.27, [.02, 3.585, 5.59, 7.595]), (1.50, [1.09, 3.225, 5.36, 7.495]),
                 (2.74, [1.09, 3.225, 5.36, 7.495])],
    'ten': [(.40, [.05]), (1.35, [3.23]), (.32, [5.36, 7.45]), (1.50, [5.36, 7.45]),
            (2.70, [1.15, 3.23, 5.36, 7.45])],
    'eight': [(.40, [.05]), (1.35, [3.23]), (.52, [5.30, 7.36]),
              (2.62, [1.20, 3.23, 5.30, 7.36])],
    'spaced': [(.40, [.05]), (.66, [4.48, 7.06]), (2.40, [1.90, 4.48, 7.06])],
}


def layout(roof, option):
    p = next(p for p in roof['planes'] if p['id'] == 'rear_flat')
    angle = math.radians(roof['gardenBearingDeg'] - 90)
    c, s = math.cos(angle), math.sin(angle)
    for south, offsets in ROWS[option]:
        for east in offsets:
            yield (south*c-east*s, p['polygon'][0][1]+south*s+east*c, p['z']['c0']), angle


def study_layouts(roof):
    # Intermediate counts use subsets of the checked drawings, favouring the southern row.
    for name, order in [('spaced', [5, 6, 4, 1, 3, 2]), ('eight', [1, 3, 4, 5, 6, 7, 8, 2]),
                        ('ten', [1, 2, 3, 4, 6, 7, 8, 9, 10, 5]), ('capacity', [*range(2, 13), 1])]:
        positions = [p for p, _ in layout(roof, name)]
        assert sorted(order) == list(range(1, len(positions)+1))
        for count in range(1 if name == 'spaced' else len(order)-1, len(order)+1):
            yield count, [positions[i-1] for i in sorted(order[:count])]


def module(house):
    from lib import envelope as E
    E.FALLBACK.update(pv_cell=('#172637', .24), pv_grid=('#58636C', .38), pv_frame=('#17191D', .32))
    m = E._Mesh()
    w, h = WIDTH/2, HEIGHT/2
    frame = ((0, THICKNESS*S/2, .25), (1, 0, 0), (0, C, S), (0, -S, C))
    m.box((-w, -h, 0), (w, h, THICKNESS), 'pv_frame', frame)
    m.box((.017-w, .017-h, THICKNESS-.002), (w-.017, h-.017, THICKNESS+.0001), 'pv_cell', frame)
    for i in range(1, 18):
        x = (w-.018)*(i/9-1)
        m.box((x-.001, .018-h, .029), (x+.001, h-.018, .0303), 'pv_grid', frame)
    for i in range(1, 6):
        y = (h-.018)*(i/3-1)
        m.box((.018-w, y-.001, .029), (w-.018, y+.001, .0304), 'pv_grid', frame)
    # B5605341 channels. Hole locations, feet and spacing are illustrative.
    for x in (-.56, .56):
        for width, start, end in [(.056, (-.52, .006), (.3464, .006)),
                                  (.061, (.278, .024), (.513, .024+.470*math.sin(math.pi/3)))]:
            r = width/2
            m.prism([(-r, 0), (r, 0), (r, .032), (r-.002, .032), (r-.002, .002),
                     (.002-r, .002), (.002-r, .032), (-r, .032)], (x, *start), (x, *end), 'steel_black')
        for y in (-.47, -.08, .30):
            m.box((x-.03, y-.055, 0), (x+.03, y+.055, .006), 'pipe_black')
        m.box((x-.026, -.52, .008), (x+.026, -.49, .063), 'steel_black')
    return m.obj(house, 'roof.pv', 'roof', 'fit', solid=True, lm='dynamic')


def main():
    import bpy
    from mathutils import Vector
    sys.path.insert(0, str(ROOT / 'blender'))
    from lib import ctx, lighting
    house = ctx.House.load()
    sc = bpy.context.scene
    assert 'roof.aerial' in sc.objects, 'Build the current envelope first'
    lighting.DEVICE = 'CPU'
    lighting.setup_cycles(12, (1500, 920))
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.view_settings.exposure = .35
    sun = sc.objects['sun']
    sun.rotation_euler = Vector((-1, -.01745, -math.tan(math.radians(38.5)))).to_track_quat('-Z', 'Y').to_euler()
    cam = sc.camera = bpy.data.objects.new('Roof study', bpy.data.cameras.new('Roof study'))
    sc.collection.objects.link(cam)
    cam.location = (10.4, 6.4, 19.8)
    cam.rotation_euler = (Vector((1.1, 11.6, 8.95))-cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type, cam.data.ortho_scale = 'ORTHO', 13.9
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
            area.spaces.active.overlay.show_overlays = False
            area.spaces.active.shading.color_type = 'MATERIAL'
    template = module(house)
    for col in list(template.users_collection):
        col.objects.unlink(template)
    for option in ('existing', *ROWS):
        if option != 'existing':
            col = house.col('Solar • ' + option)
            for i, (origin, angle) in enumerate(layout(house.spec['roof'], option), 1):
                ob = template.copy()
                ob.name = f'roof.{option}.{i:02d}'
                ob.location, ob.rotation_euler.z = origin, math.pi/2 + angle
                col.objects.link(ob)
            assert len(col.objects) == dict(capacity=12, ten=10, eight=8, spaced=6)[option]
            bpy.ops.wm.save_as_mainfile(filepath=str(OUT / (option + '.blend')))
        sc.render.filepath = str(OUT / (option + '.png'))
        bpy.ops.render.render(write_still=True)
        if option != 'existing':
            bpy.data.collections.remove(col)
    print('SOLAR OK')


if __name__ == '__main__':
    main()
