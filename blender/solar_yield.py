"""Build the solar viewer assets from existing.blend and ten years of ERA5 hourly records."""
import json
import math
import sys
from pathlib import Path
from urllib.request import urlopen

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import ctx, materials
from solar import ROOT, ROWS, WIDTH, HEIGHT, C, S, layout, module

ASSETS = ROOT / 'docs/assets'
WEATHER = ROOT / 'build/solar/era5.json'
URL = ('https://archive-api.open-meteo.com/v1/archive?latitude=51.51&longitude=-0.28'
       '&start_date=2015-01-01&end_date=2024-12-31&models=era5&wind_speed_unit=ms'
       '&hourly=temperature_2m,wind_speed_10m,shortwave_radiation,diffuse_radiation,direct_normal_irradiance,cloud_cover')


def weather():
    if not WEATHER.exists():
        WEATHER.parent.mkdir(exist_ok=True, parents=True)
        with urlopen(URL, timeout=120) as response:
            data = json.load(response)
        WEATHER.write_text(json.dumps(data))
    data = json.loads(WEATHER.read_bytes())
    assert data['utc_offset_seconds'] == 0 and data['hourly_units']['wind_speed_10m'] == 'm/s'
    h = data['hourly']
    time = np.array(h['time'], dtype='datetime64[h]')
    assert np.array_equal(time, np.arange('2015-01-01', '2025-01-01', dtype='datetime64[h]'))
    keep = ['02-29' != t[5:10] for t in h['time']]

    def series(key, solar=False):
        x = np.asarray(h[key], dtype=float)
        assert np.isfinite(x).all()
        # Open-Meteo radiation describes the preceding hour. Midnight in London is dark.
        following = np.roll(x, -1)
        return (following if solar else (x+following)/2)[keep].reshape(10, 8760)

    return (series('shortwave_radiation', True), series('direct_normal_irradiance', True),
            series('diffuse_radiation', True), series('temperature_2m'), series('wind_speed_10m'),
            series('cloud_cover'), data['elevation'])


def sunlight(angle):
    # NOAA fractional-year equations, hourly midpoints in GMT, east/north/up to house axes.
    h = np.arange(8760) + .5
    g = 2*np.pi*(h-12)/8760
    cos, sin = np.cos, np.sin
    eq = 229.18*(.000075+.001868*cos(g)-.032077*sin(g)-.014615*cos(2*g)-.040849*sin(2*g))
    dec = (.006918-.399912*cos(g)+.070257*sin(g)-.006758*cos(2*g)+.000907*sin(2*g)
           -.002697*cos(3*g)+.00148*sin(3*g))
    ha = np.radians((h % 24-12)*15+eq/4-.28)
    lat = np.radians(51.51)
    east = -cos(dec)*sin(ha)
    north = cos(lat)*sin(dec)-sin(lat)*cos(dec)*cos(ha)
    up = sin(lat)*sin(dec)+cos(lat)*cos(dec)*cos(ha)
    rays = np.column_stack((-north*cos(angle)-east*sin(angle), east*cos(angle)-north*sin(angle), up))
    assert 60 < np.degrees(np.arcsin(up[171*24+12])) < 63 and 14 < np.degrees(np.arcsin(up[354*24+12])) < 16
    return rays, np.where(up > 0, np.maximum(0, C*up-S*north), 0)


def visibility(objects, centres, angle, rays, incidence):
    vertices, faces, points = [], [], []
    for ob in objects:
        offset = len(vertices)
        vertices.extend(ob.matrix_world @ v.co for v in ob.data.vertices)
        faces.extend([offset+i for i in p.vertices] for p in ob.data.polygons)
    e = Vector((-math.sin(angle), math.cos(angle), 0))
    n = Vector((-C*math.cos(angle), -C*math.sin(angle), S))
    normal = e.cross(n)
    for centre in centres:
        top = Vector(centre) + Vector((0, 0, .25)) + normal*.0304 - Vector(normal.xy).to_3d()*.015
        i = len(vertices)
        vertices.extend(top + e*(u*WIDTH/2) + n*(v*HEIGHT/2) for u, v in [(-1,-1),(1,-1),(1,1),(-1,1)])
        faces.append([i, i+1, i+2, i+3])
        points.extend(top + normal*.001 + e*(u*WIDTH) + n*(v*HEIGHT)
                      for u in (np.arange(16)+.5)/16-.5 for v in (np.arange(12)+.5)/12-.5)
    tree = BVHTree.FromPolygons(vertices, faces)

    def fraction(direction):
        return sum(tree.ray_cast(p, direction, 200)[0] is None for p in points) / len(points)

    beam = np.array([fraction(Vector(ray)) if lit else 0 for ray, lit in zip(rays, incidence)])
    # Equal solid angle hemisphere samples, weighted by incidence on the tilted glass.
    sky = [Vector((math.cos(a)*math.sqrt(1-z*z), math.sin(a)*math.sqrt(1-z*z), z))
           for z in (np.arange(12)+.5)/12 for a in np.arange(32)*math.tau/32]
    diffuse = np.average([fraction(d) for d in sky], weights=[max(0, normal.dot(d)) for d in sky])
    return beam, diffuse


def export_scene(house, objects):
    # A lightweight, unbaked model for changing solar angles without touching the walkthrough.
    palette = dict(flat_felt='909ba2', slate='495365', render_sandstone='d7c4a4', env_pipe_black='222c32',
                   glass_clear='507389', env_velux_grey='374356', silver_satin='939ea9', env_steel_black='202730',
                   env_pv_cell='11385e', env_pv_frame='0c1d30', env_pv_grid='557a9a', site_concrete='b7b4ab',
                   env_lead_dark='596878', env_chimney_render='bfbbb2', stock_brick_grey='917967')
    bpy.ops.object.select_all(action='DESELECT')
    for ob in [*objects, module(house)]:
        if ob.name.startswith('neighbours.'):
            colour = 'adb9bd'
        else:
            colour = 'dedad0'
        for slot in ob.material_slots:
            hx = palette.get(slot.material.name.split('.')[0], colour)
            slot.material = materials.solid('study_'+hx, '#'+hx, .68)
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(ASSETS/'solar.glb'), use_selection=True,
                              export_texcoords=False, export_animations=False, export_cameras=False)


house = ctx.House.load()
roof = house.spec['roof']
angle = math.radians(roof['gardenBearingDeg']-90)
objects = [o for o in bpy.context.scene.objects if o.type == 'MESH' and o.get('room') in ('roof','facade','neighbours')
           and max((o.matrix_world @ v.co).z for v in o.data.vertices) > 8.45]
assert {'roof.aerial', 'roof.parapet', 'neighbours.east', 'facade.soil_stack'} <= {o.name for o in objects}
ghi, dni, dhi, temp, wind, cloud, elevation = weather()
rays, incidence = sunlight(angle)
height = next(p['z']['c0'] for p in roof['planes'] if p['id'] == 'rear_flat')
wind *= ((height+.25)/10)**.22
direct = dni * incidence
sky = dhi * (1+C)/2
ground = ghi * .2 * (1-C)/2


def watts(count, beam, diffuse):
    poa = np.where(rays[:, 2] > 0, direct*beam + sky*diffuse + ground, 0)
    cell = temp + poa/(25+6.84*wind)
    return np.rint(count*.5*poa*(1-.003*(cell-25))).astype(int)


base = watts(1, 1, 1)
result = dict(height=height, elevation=elevation, angle=angle, rays=rays.round(5).tolist(),
              temp=temp.mean(0).round(1).tolist(), wind=wind.mean(0).round(1).tolist(),
              cloud=cloud.mean(0).round().astype(int).tolist(), open=base.ravel().tolist(), layouts={})
print('Unshaded AC kWh/kWp at 14% losses', base.sum()*.86/5000, flush=True)
for option in ROWS:
    centres = [p for p, _ in layout(roof, option)]
    count = len(centres)
    beam, diffuse = visibility(objects, centres, angle, rays, incidence)
    dc = watts(count, beam, diffuse)
    assert np.all(dc >= 0) and np.all(dc <= (base+1)*count) and 0 < diffuse <= 1
    print(option, 'sky', diffuse, 'AC kWh at 14% losses', dc.sum()*.86/10000, flush=True)
    result['layouts'][count] = dict(centres=centres, sky=round(float(diffuse), 4), dc=dc.ravel().tolist(),
                                   shade=np.where(incidence > 0, np.rint(100*(1-beam)), 0).astype(int).tolist())
export_scene(house, objects)
(ASSETS/'solar.json').write_text(json.dumps(result, separators=(',', ':'), allow_nan=False))
print('SOLAR YIELD OK')
