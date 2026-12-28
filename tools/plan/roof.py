"""Verify the south-facing packing and issue a roof study from the Blender layouts."""
import json
import math
import sys
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'blender'))
from solar import ROOT, OUT, WIDTH, DEPTH, layout

house = json.loads((ROOT / 'spec/house.json').read_text(encoding='utf-8'))
roof = house['roof']
planes = {p['id']: Polygon(p['polygon']) for p in roof['planes']}
rear, dormer = planes['rear_flat'], planes['stair_dormer']
x0, y0, x1, y1 = rear.bounds
front = dormer.bounds[1]
wall = roof['partyParapet']
toe = x0 + wall['width'] + wall['flashing']
a = roof['aerial']
x, y = a['centre']
r = a['base']/2
angle = math.radians(roof['gardenBearingDeg'] - 90)
c, s = math.cos(angle), math.sin(angle)


def plan(g):
    return affinity.affine_transform(g, [-s, c, -c, -s, -y0*c, y0*s])


deck = plan(rear.union(dormer))
border = plan(box(x0, front, toe, y1))
light = plan(Polygon(next(f['polygon'] for f in house['features'] if f['id'] == 'skylight')).buffer(.07, join_style=2))
base = plan(box(x-r, y-r, x+r, y+r))
lead = plan(LineString([(x, y), (x+r, y-r), (x+r+.09, y-r-.04), (x1+.03, a['cableExitY'])]))
clear = plan(rear.union(dormer).intersection(box(toe, front, x1, y1))).difference(light).difference(base)


def verify():
    # Every rectangle must cross a cut. Each cut can hold only whole, disjoint long edges.
    cuts = [-2.55, -1.51, -.46]
    limits = [clear.bounds[1], *cuts, clear.bounds[3]]
    assert max(b-a for a, b in zip(limits, limits[1:])) < DEPTH
    bound = 0
    for n in cuts:
        spans = clear.intersection(LineString([(-5, n), (10, n)]))
        lengths = [g.length for g in getattr(spans, 'geoms', [spans])]
        print('Cut', n, [round(k, 3) for k in lengths])
        bound += sum(int(k/WIDTH) for k in lengths)
    for name, count in [('capacity', bound), ('ten', 10), ('eight', 8), ('spaced', 6)]:
        panels = []
        for (u, v, _), _angle in layout(roof, name):
            e, n = plan(Point(u, v)).coords[0]
            p = box(e-WIDTH/2, n-DEPTH/2, e+WIDTH/2, n+DEPTH/2)
            assert clear.contains(p) and all(p.distance(q) >= .02 for q in panels)
            for dx in (-.56, .56):
                rail = box(e+dx-.031, n-.52, e+dx+.031, n+.36)
                assert rail.distance(lead) > .008
            panels.append(p)
        assert len(panels) == count
        print(name, len(panels), 'minimum deck, light, base, parapet and panel gaps (m)',
              [round(min(p.distance(g) for p in panels), 3) for g in (deck.boundary, light, base, border)],
              round(min(p.distance(q) for i, p in enumerate(panels) for q in panels[:i]), 3))
        yield name, panels


def sheet(pdf, name, panels, number, title, caption, notes):
    ink, sea, amber = '#142c40', '#08776e', '#b24b14'
    fig = plt.figure(figsize=(11.69, 16.54))
    fig.text(.055, .953, 'ROOF STUDY     /     28 DEC 2026', color=sea, weight='bold', size=12)
    fig.text(.945, .953, f'{number:02d}   /   05', ha='right', color=sea, weight='bold', size=12)
    fig.text(.055, .906, title, size=28, weight='bold', color=ink)
    fig.text(.055, .877, caption, size=13, color=ink)
    ax = fig.add_axes([.045, .548, .91, .309], aspect='equal', xlim=(-4.4, 9.8), ylim=(-4.65, 1.94))
    ax.axis('off')
    for poly, fill in [(deck, '#eef2f4'), (border, '#b8c5c8'), (light, '#bde2eb'), (base, '#f4d0ad')]:
        ax.fill(*poly.exterior.xy, facecolor=fill, edgecolor=ink, linewidth=1)
    ax.plot(*lead.xy, color=amber, lw=1.5, ls='--')
    for i, p in enumerate(panels, 1):
        ax.fill(*p.exterior.xy, color=ink, alpha=.92)
        e, n = p.centroid.coords[0]
        ax.plot([e-WIDTH/2+.03, e+WIDTH/2-.03], [n-DEPTH/2+.03]*2, color='#24b8a6', lw=2.6)
        ax.text(e, n, f'{i:02d}', color='white', weight='bold', ha='center', va='center', size=12)
    for poly, label in [(light, 'Rooflight'), (base, 'Aerial')]:
        ax.text(*poly.centroid.coords[0], label, ha='center', va='center', color=ink, size=9, weight='bold')
    ax.text(2.7, 1.11, 'NORTH   /   PARTY WALL', ha='center', color=sea, weight='bold')
    ax.text(4.4, -4.31, 'SOUTH   /   SIDE PASSAGE', ha='center', color=sea, weight='bold')
    ax.text(-4.18, -.33, 'STREET', rotation=90, ha='center', va='center', color=ink)
    ax.text(9.55, -1.4, 'GARDEN', rotation=90, ha='center', va='center', color=ink)
    for start, end, pos, label, rot in [
            ((-3.34, 1.56), (0, 1.56), (-1.67, 1.56), f'{y0-front:.3f} m', 0),
            ((0, 1.56), (8.73, 1.56), (4.36, 1.56), f'{y1-y0:.2f} m', 0),
            ((9.08, .74), (9.08, -3.59), (9.08, -1.43), f'{x1-x0:.2f} m', 90),
            ((-3.72, .79), (-3.72, -1.30), (-3.72, -.25), f'{dormer.bounds[2]-x0:.2f} m', 90)]:
        ax.annotate('', end, start, arrowprops=dict(arrowstyle='|-|', color=ink, lw=.9))
        ax.text(*pos, label, ha='center', va='center', rotation=rot, color=ink, backgroundcolor='white', size=11)
    ax.text(-3.28, -2.63, 'Stair dormer + rear roof', color=ink, weight='bold', size=11)
    ax.text(-3.28, -3.04, 'Estimated dimensions', color=ink, size=10)
    ax.text(-3.28, -3.45, 'Dashed line   /   aerial cable', color=amber, size=10)
    if panels:
        ax.text(-3.28, -3.86, 'Teal line   /   low edge', color=sea, size=10)
    for j, line in enumerate(notes):
        fig.text(.055, .527-.021*j, line, size=12.3, color=ink if j < 2 else amber)
    view = fig.add_axes([.055, .083, .89, .385])
    view.imshow(plt.imread(OUT / (name+'.png')))
    view.axis('off')
    fig.text(.055, .052, 'Concept only  /  Confirm dimensions, access, wind resistance, fixings and roof capacity before ordering.',
             color=ink, size=11.2, weight='bold')
    fig.text(.055, .031, 'Anker SOLIX RS50S 500 W   •   B5605341 mount   •   20° tilt   •   180° target azimuth   •   See spec/roof.md for assumptions.',
             color=sea, size=10)
    pdf.savefig(fig)
    plt.close(fig)


if __name__ == '__main__':
    options = dict(verify())
    with PdfPages(OUT / 'roof-study.pdf') as pdf:
        sheet(pdf, 'existing', [], 1, 'Existing flat roof', 'The main deck and stair dormer form one L-shaped surface.', [
            f'The rear roof covers {rear.area:.1f} m² and the dormer adds {dormer.area:.1f} m². The model reserves 330 mm along the shared wall.',
            'The model uses a 900 mm square skylight opening and a 960 mm square aerial base on four concrete slabs.',
            'Check the clear width, roof falls and aerial position on site. The footage gives no independent scale.'])
        sheet(pdf, 'capacity', options['capacity'], 2, '12 panels   /   6.0 kWp', 'Maximum geometric fit with the aerial retained. Three rows of four face south.', [
            'Each module projects 1,961 × 1,076 mm onto the roof. The twelve modules alone weigh 336 kg.',
            'Row gaps are 154 and 164 mm. The low sun casts shadows across the next row, as the view below shows.',
            'Only 130 mm to the edge and 150 mm to the base at the closest points. No aisle. Cable passes beneath panels 05 and 09.'])
        sheet(pdf, 'ten', options['ten'], 3, '10 panels   /   5.0 kWp', 'A staggered layout increases the roof edge clearance and uses three rows towards the garden.', [
            'The ten modules weigh 280 kg before the brackets and fixings. Four run along the side passage.',
            'Two frames sit behind the front pair and four behind the rear pair. The cable runs below the first southern panel.',
            'The three closely spaced rows at the garden end are vulnerable to shading. Check roof access and drainage.'])
        sheet(pdf, 'eight', options['eight'], 4, '8 panels   /   4.0 kWp', 'Two rows of four. One module steps around the aerial in the northern row.', [
            'The eight modules weigh 224 kg before the brackets and fixings. The dormer carries one end of panel 01.',
            'The two pairs nearest the garden have just over a metre between rows. The pair by the aerial sits closer together.',
            'Verify the cable route under the first southern panel and the clearance to the edge of the roof.'])
        sheet(pdf, 'spaced', options['spaced'], 5, '6 panels   /   3.0 kWp', 'A comparison with wider gaps for access and less shading. Two rows of three face south.', [
            'The six modules weigh 168 kg before the brackets and fixings. The panel nearest the skylight sits further north.',
            'The aligned rows leave 664 mm between frames. Sun from due south clears the next row above roughly 30°.',
            'The aerial, stack and neighbouring roof can still cast shadows. Compare yields in the solar calculator.'])
    print('ROOF PLAN OK')
