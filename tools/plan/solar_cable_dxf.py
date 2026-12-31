"""Generate standard AutoCAD R2010 DXF (1:1 mm) for solar DC cable routing & estimation.
Option 1 (Basement: outside + 400 mm wall + basement) and Option 2 (Bottom Sidewalk).
Hardware: Anker SOLIX Solarbank 4 E5000 Pro + 1x BP5000 (IP66 weatherproof, NO enclosure) + 8x RS50S.
All solar DC cables are on layer SOLAR-CABLE (ACI 1 = RED, lineweight 0.50 mm).
"""
import json
import math
import sys
from pathlib import Path

import ezdxf
from ezdxf.enums import TextEntityAlignment as TA

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "blender"))
from solar import layout, WIDTH, DEPTH

HOUSE = json.loads((REPO / "spec/house.json").read_text(encoding="utf-8"))
OUT_DXF = REPO / "docs/assets/solar-cable-plan.dxf"

# =====================================================================
# VERIFIED GEOMETRY (ALL VALUES IN MILLIMETRES, 1:1 TRUE SCALE)
# =====================================================================
# Unit: Anker SOLIX Solarbank 4 E5000 Pro (460 W x 305 H x 355 D) on BP5000 (460 W x 254 H x 332.5 D)
UNIT_W = 460
UNIT_H = 559      # 305 + 254
UNIT_D = 355
PORT_H = 450      # approximate PV input port height above unit base (right side of E5000 Pro)

# Roof & wall key coords (mm)
DROP_X, DROP_Y, DROP_Z = 3450, 13850, 8870
PAVE_Z = -300
PLINTH_TOP_Z = -80

OPT1_HZ = 3400         # horizontal run height across flank_F, kitchen_K, east_E
OPT1_EY = 8050         # vertical drop on east_E (500 mm south of boiler flue at Y=8550)
OPT1_ENTRY_Z = -360    # core-drill centre (50 mm below basement ceiling -310)
EXT_WALL_E = 4650      # outer render face of east_E
EWI_THK = 100          # external wall insulation (4650 -> 4550)
MASONRY_THK = 280      # retaining / masonry wall w_b_e (4530 -> 4250; +20mm render/cavity -> 300 total)
B_WALL_E = 4250        # basement inner east face -> total wall thickness = 400 mm
WALL_THK = EXT_WALL_E - B_WALL_E  # 400 mm
B_WALL_N = 8730        # basement inner north face
B_WALL_W = 1250        # basement inner west face
B_WALL_S = 5190        # basement inner south face
B_FLOOR_Z = -2310
B_CEIL_Z = -310
B_RUN_NY = 8680        # 50 mm off north inner face
B_UNIT_X0 = 1750       # E5000 Pro backed against N wall, east of netcab (1250..1700)
B_PORT_X = B_UNIT_X0   # PV ports on right side facing out (west side in plan)
B_PORT_Z = B_FLOOR_Z + PORT_H  # -1860 mm

OPT2_PORT_Z = PAVE_Z + PORT_H  # +150 mm (unit sits directly on paving -300, IP66 weatherproof)
OPT2_UNIT_Y0 = 13620           # 460 mm wide (13620..14080), centred near drop line

# 8-panel roof layout
roof_spec = HOUSE["roof"]
panels_raw = list(layout(roof_spec, "eight"))


def panel_corners_mm(cx, cy, ang, w=DEPTH, l=WIDTH):
    ey = (-math.sin(ang), math.cos(ang))
    ex = (math.cos(ang), math.sin(ang))
    hw, hl = w / 2, l / 2
    return [
        ((cx - hw * ex[0] - hl * ey[0]) * 1000, (cy - hw * ex[1] - hl * ey[1]) * 1000),
        ((cx + hw * ex[0] - hl * ey[0]) * 1000, (cy + hw * ex[1] - hl * ey[1]) * 1000),
        ((cx + hw * ex[0] + hl * ey[0]) * 1000, (cy + hw * ex[1] + hl * ey[1]) * 1000),
        ((cx - hw * ex[0] + hl * ey[0]) * 1000, (cy - hw * ex[1] + hl * ey[1]) * 1000),
    ]


# 4 parallel pairs (2x RS50S in PARALLEL per MPPT — max 60 VDC!)
PAIR_SPECS = [
    dict(id="Pair 1", panels=(1, 5), exit=(2600, 10500), desc="P01+P05 parallel (Street/Dormer)"),
    dict(id="Pair 2", panels=(2, 6), exit=(2560, 12010), desc="P02+P06 parallel (Mid-South)"),
    dict(id="Pair 3", panels=(3, 7), exit=(2530, 14080), desc="P03+P07 parallel (Mid-North)"),
    dict(id="Pair 4", panels=(4, 8), exit=(2490, 16140), desc="P04+P08 parallel (Garden End)"),
]
for ps in PAIR_SPECS:
    ps["dx"] = abs(DROP_X - ps["exit"][0])
    ps["dy"] = abs(DROP_Y - ps["exit"][1])
    ps["len"] = ps["dx"] + ps["dy"]

ROOF_SUM_1WAY = sum(ps["len"] for ps in PAIR_SPECS)  # 11330 mm

# Option 1 exact breakdown (mm)
OPT1_OUTSIDE = [
    ("Roof edge / fascia wrap",                    150),
    ("Drop on flank_F (Z 8870 -> 3400)",           DROP_Z - OPT1_HZ),
    ("Horiz. on flank_F (Y 13850 -> 9030)",        DROP_Y - 9030),
    ("Horiz. on kitchen_K (X 3450 -> 4650)",       4650 - 3450),
    ("Horiz. on east_E past flue (Y 9030 -> 8050)", 9030 - OPT1_EY),
    ("Drop on east_E (Z 3400 -> -360 entry)",      OPT1_HZ - OPT1_ENTRY_Z),
    ("Conduit crossover / saddle allowance",       150),
    ("Exterior drip loop before wall gland",       250),
]
OPT1_WALL = [
    ("east_E wall thickness (100 EWI + 300 mas.)", WALL_THK),
]
OPT1_BASEMENT = [
    ("Basement E wall north (Y 8050 -> 8680)",     B_RUN_NY - OPT1_EY),
    ("Basement N wall west (X 4250 -> 1750 port)", B_WALL_E - B_PORT_X),
    ("Basement drop to PV port (Z -360 -> -1860)", OPT1_ENTRY_Z - B_PORT_Z),
]
O1_EXT_MM = sum(v for _, v in OPT1_OUTSIDE)
O1_WALL_MM = sum(v for _, v in OPT1_WALL)
O1_BSMT_MM = sum(v for _, v in OPT1_BASEMENT)
O1_1WAY_MM = O1_EXT_MM + O1_WALL_MM + O1_BSMT_MM

# Option 2 exact breakdown (mm) — NO ENCLOSURE, IP66 stack on paving
OPT2_OUTSIDE = [
    ("Roof edge / fascia wrap",                    150),
    ("Drop on flank_F (Z 8870 -> +150 PV port)",   DROP_Z - OPT2_PORT_Z),
    ("AC conduit crossover saddle (Z 3880)",       100),
]
O2_1WAY_MM = sum(v for _, v in OPT2_OUTSIDE)

# Totals (in metres)
def calc(route_1way_mm, slack_per_cond_m):
    r_m = route_1way_mm / 1000.0
    pairs_1way = [ps["len"] / 1000.0 + r_m for ps in PAIR_SPECS]
    exact_full = sum(pairs_1way) * 2.0
    with_slack = exact_full + 8.0 * slack_per_cond_m
    with_10 = with_slack * 1.10
    exact_edge = r_m * 8.0
    edge_slack = exact_edge + 8.0 * slack_per_cond_m
    edge_10 = edge_slack * 1.10
    return dict(
        r_m=r_m, pairs_1way=pairs_1way,
        exact_full=exact_full, with_slack=with_slack, with_10=with_10,
        exact_edge=exact_edge, edge_slack=edge_slack, edge_10=edge_10,
    )

T1 = calc(O1_1WAY_MM, 1.5)
T2 = calc(O2_1WAY_MM, 1.0)


def op_mm(oid):
    o = next(x for x in HOUSE["openings"] if x["id"] == oid)
    cx, cy = o["center"]
    w, ht, sill = o["width"], o["height"], o["sill"] + o.get("floorZ", 0)
    return dict(
        cx=cx * 1000, cy=cy * 1000, w=w * 1000,
        z0=sill * 1000, z1=(sill + ht) * 1000,
        type=o["type"], wall=o["wall"]
    )


OPS = {k: op_mm(k) for k in [
    "w_bath2", "w_purple", "w_yellow", "w_ensuite", "w_wc", "w_utility",
    "w_dining_e_s", "w_dining_e_n", "d_back", "w_gbath"
]}


# =====================================================================
# DXF SETUP (AutoCAD R2010, MM, STANDARD LAYERS)
# =====================================================================
def new_doc():
    doc = ezdxf.new("R2010")
    doc.units = ezdxf.units.MM
    doc.header["$MEASUREMENT"] = 1
    doc.header["$LTSCALE"] = 1.0
    doc.header["$LUNITS"] = 2
    doc.header["$LUPREC"] = 0
    doc.linetypes.add("DASHED_STD", pattern=[400.0, 250.0, -150.0], description="Dashed")
    doc.linetypes.add("HIDDEN_STD", pattern=[200.0, 120.0, -80.0], description="Hidden")
    if "ISO" not in doc.styles:
        doc.styles.add("ISO", font="isocp.shx")

    layers = [
        ("SOLAR-CABLE",   1,   50, "Continuous"),   # ACI 1 = RED! 0.50 mm thick
        ("ANNO-RED",      1,   25, "Continuous"),   # Red callout text / arrows
        ("SOLAR-PANELS",  5,   25, "Continuous"),   # Blue solar panels
        ("SOLAR-UNIT",    150, 35, "Continuous"),   # Anker SOLIX E5000 Pro + BP5000
        ("ARCH-WALL",     7,   35, "Continuous"),   # Building walls / cuts
        ("ARCH-WALL-HAT", 8,   13, "Continuous"),   # Wall section hatch
        ("ARCH-ROOF",     8,   25, "Continuous"),   # Roof outline / parapet
        ("ARCH-OPENING",  4,   18, "Continuous"),   # Windows / doors (cyan)
        ("ARCH-FIXTURE",  8,   18, "Continuous"),   # Pipes, AC, flue, boiler, racks
        ("ARCH-PAVING",   9,   18, "Continuous"),   # Paving / ground
        ("AERIAL-COAX",   30,  18, "DASHED_STD"),   # Orange dashed existing coax
        ("DIMS",          3,   18, "Continuous"),   # Green native CAD dimensions
        ("ANNO",          7,   20, "Continuous"),   # Black/white notes & titles
        ("FRAME",         8,   25, "Continuous"),   # Sheet frames
    ]
    for name, aci, lw, ltype in layers:
        doc.layers.add(name, color=aci, lineweight=lw, linetype=ltype)

    doc.dimstyles.new("SOLAR50", dxfattribs={
        "dimtxsty": "ISO", "dimtxt": 180, "dimtsz": 90, "dimasz": 90,
        "dimexo": 80, "dimexe": 120, "dimgap": 60,
        "dimtad": 1, "dimtih": 0, "dimtoh": 0,
        "dimdec": 0, "dimlunit": 2, "dimzin": 8,
        "dimclrd": 256, "dimclre": 256, "dimclrt": 256,
    })
    doc.dimstyles.new("SOLAR20", dxfattribs={
        "dimtxsty": "ISO", "dimtxt": 75, "dimtsz": 35, "dimasz": 35,
        "dimexo": 35, "dimexe": 50, "dimgap": 25,
        "dimtad": 1, "dimtih": 0, "dimtoh": 0,
        "dimdec": 0, "dimlunit": 2, "dimzin": 8,
        "dimlfac": 1.0 / 1.8,   # true mm for 1.8x enlarged detail on Sheet 3
        "dimclrd": 256, "dimclre": 256, "dimclrt": 256,
    })
    return doc


def rect(msp, x, y, w, h, layer, hatch_pat=None, hatch_scale=1.0, lt=None):
    pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    attr = {"layer": layer}
    if lt:
        attr["linetype"] = lt
    msp.add_lwpolyline(pts, close=True, dxfattribs=attr)
    if hatch_pat:
        hp = msp.add_hatch(color=256, dxfattribs={"layer": layer})
        if hatch_pat == "SOLID":
            hp.set_solid_fill(color=256)
        else:
            hp.set_pattern_fill(hatch_pat, color=256, scale=hatch_scale)
        hp.paths.add_polyline_path(pts, is_closed=True)


def txt(msp, x, y, s, h=180, layer="ANNO", align=TA.MIDDLE_LEFT, rot=0):
    t = msp.add_text(s, height=h, dxfattribs={"layer": layer, "style": "ISO", "rotation": rot})
    t.set_placement((x, y), align=align)
    return t


def add_dim(msp, p1, p2, base, angle=0, dimstyle="SOLAR50", layer="DIMS"):
    msp.add_linear_dim(base=base, p1=p1, p2=p2, angle=angle, dimstyle=dimstyle, dxfattribs={"layer": layer}).render()


def cable_poly(msp, pts, layer="SOLAR-CABLE", width=45):
    """Heavy red LWPolyline with constant global width so cables read boldly in every CAD viewer."""
    msp.add_lwpolyline(pts, close=False, dxfattribs={"layer": layer, "const_width": width})


def sheet_frame(msp, x0, y0, w, h, num, title, subtitle):
    rect(msp, x0, y0, w, h, "FRAME")
    msp.add_line((x0, y0 + h - 1050), (x0 + w, y0 + h - 1050), dxfattribs={"layer": "FRAME"})
    txt(msp, x0 + 350, y0 + h - 410, f"SHEET {num:02d}/05 — {title}", h=220, layer="ANNO")
    txt(msp, x0 + 350, y0 + h - 770, subtitle, h=145, layer="ARCH-FIXTURE")
    txt(msp, x0 + w - 350, y0 + 230, "ALL DIMENSIONS IN MM (1:1 TRUE SCALE)  |  RED = SOLAR DC CABLES",
        h=130, layer="ANNO-RED", align=TA.MIDDLE_RIGHT)


# =====================================================================
# SHEET 1: FLAT ROOF PLAN (8x RS50S -> 4 PARALLEL PAIRS IN RED)
# =====================================================================
def draw_sheet1(msp, ox, oy):
    sheet_frame(msp, ox, oy, 16500, 13000, 1,
                "FLAT ROOF PLAN — 8x RS50S PANELS (4 PARALLEL PAIRS)",
                "Cables highlighted in RED (SOLAR-CABLE). Drop point: X=3450, Y=13850, Z=8870 mm.")

    # Transform: u = Y - 5000, v = -X + 7500 (centred inside frame)
    def P(x, y):
        return (ox + 1500 + (y - 5000), oy + 8000 - x)

    # rear_flat + stair_dormer
    rear = [P(x * 1000, y * 1000) for x, y in next(p for p in roof_spec["planes"] if p["id"] == "rear_flat")["polygon"]]
    dorm = [P(x * 1000, y * 1000) for x, y in next(p for p in roof_spec["planes"] if p["id"] == "stair_dormer")["polygon"]]
    msp.add_lwpolyline(rear, close=True, dxfattribs={"layer": "ARCH-ROOF"})
    msp.add_lwpolyline(dorm, close=True, dxfattribs={"layer": "ARCH-ROOF"})

    # Party wall + flashing strip (X = -880..-550)
    para = [P(-880, 5385), P(-550, 5385), P(-550, 17460), P(-880, 17460)]
    msp.add_lwpolyline(para, close=True, dxfattribs={"layer": "ARCH-WALL"})
    hp = msp.add_hatch(color=256, dxfattribs={"layer": "ARCH-WALL-HAT"})
    hp.set_pattern_fill("ANSI31", color=256, scale=180)
    hp.paths.add_polyline_path(para, is_closed=True)

    # Skylight
    sky = [P(x * 1000, y * 1000) for x, y in next(f["polygon"] for f in HOUSE["features"] if f["id"] == "skylight")]
    msp.add_lwpolyline(sky, close=True, dxfattribs={"layer": "ARCH-OPENING"})
    cx_s = sum(p[0] for p in sky) / 4
    cy_s = sum(p[1] for p in sky) / 4
    txt(msp, cx_s, cy_s, "SKYLIGHT 900x900", h=140, layer="ARCH-OPENING", align=TA.MIDDLE_CENTER)

    # Aerial base + dashed coax
    ax_c, ay_c = roof_spec["aerial"]["centre"][0] * 1000, roof_spec["aerial"]["centre"][1] * 1000
    ar = roof_spec["aerial"]["base"] * 500
    abase = [P(ax_c - ar, ay_c - ar), P(ax_c + ar, ay_c - ar), P(ax_c + ar, ay_c + ar), P(ax_c - ar, ay_c + ar)]
    msp.add_lwpolyline(abase, close=True, dxfattribs={"layer": "ARCH-FIXTURE"})
    txt(msp, *P(ax_c, ay_c), "AERIAL", h=130, layer="ARCH-FIXTURE", align=TA.MIDDLE_CENTER)
    coax = [P(ax_c, ay_c), P(ax_c + ar, ay_c - ar), P(ax_c + ar + 90, ay_c - ar - 40),
            P(3480, roof_spec["aerial"]["cableExitY"] * 1000)]
    msp.add_lwpolyline(coax, close=False, dxfattribs={"layer": "AERIAL-COAX"})

    # 8 solar panels
    p_centers = {}
    for i, ((px, py, _), ang) in enumerate(panels_raw, 1):
        cs = [P(cx, cy) for cx, cy in panel_corners_mm(px, py, ang)]
        msp.add_lwpolyline(cs, close=True, dxfattribs={"layer": "SOLAR-PANELS"})
        msp.add_line(cs[1], cs[2], dxfattribs={"layer": "ARCH-OPENING"})  # low south edge
        u, v = P(px * 1000, py * 1000)
        p_centers[i] = (px * 1000, py * 1000)
        txt(msp, u, v + 190, f"P{i:02d}", h=220, layer="SOLAR-PANELS", align=TA.MIDDLE_CENTER)

    # RED parallel pair jumpers (P01+P05, P02+P06, P03+P07, P04+P08) + orthogonal runs to DROP POINT
    for idx, ps in enumerate(PAIR_SPECS):
        p1, p2 = ps["panels"]
        cable_poly(msp, [P(*p_centers[p1]), P(*p_centers[p2])], width=25)
        off = (-120 + idx * 80)
        xc = 3220 + off // 2
        ex, ey = ps["exit"]
        route = [P(ex, ey), P(xc, ey), P(xc, DROP_Y + off), P(DROP_X, DROP_Y + off)]
        cable_poly(msp, route, width=40)
        msp.add_circle(P(ex, ey), 70, dxfattribs={"layer": "SOLAR-CABLE"})

    # Drop point marker
    dp = P(DROP_X, DROP_Y)
    msp.add_circle(dp, 190, dxfattribs={"layer": "SOLAR-CABLE"})
    msp.add_circle(dp, 100, dxfattribs={"layer": "SOLAR-CABLE"})
    txt(msp, dp[0] + 220, dp[1] - 950, "DROP: X=3450, Y=13850, Z=8870", h=155, layer="ANNO-RED", align=TA.MIDDLE_LEFT)

    # Inline cable length labels (cleanly clear of panel borders)
    txt(msp, *P(3120, 11100), "P1: 4200", h=120, layer="ANNO-RED", align=TA.MIDDLE_CENTER)
    txt(msp, *P(3120, 12600), "P2: 2730", h=120, layer="ANNO-RED", align=TA.MIDDLE_CENTER)
    txt(msp, *P(3120, 15250), "P4: 3250", h=120, layer="ANNO-RED", align=TA.MIDDLE_CENTER)
    txt(msp, *P(3120, 14120), "P3: 1150", h=110, layer="ANNO-RED", align=TA.MIDDLE_LEFT)

    # Flank window & fixture projection markers below south edge
    for oid, lbl in [("w_bath2", "w_bath2"), ("w_dining_e_s", "w_din_s"), ("w_dining_e_n", "w_din_n")]:
        o = OPS[oid]
        p_a, p_b = P(3650, o["cy"] - o["w"] / 2), P(3650, o["cy"] + o["w"] / 2)
        msp.add_line(p_a, p_b, dxfattribs={"layer": "ARCH-OPENING"})
        txt(msp, (p_a[0] + p_b[0]) / 2, p_a[1] - (360 if oid == "w_bath2" else 180), lbl, h=125, layer="ARCH-OPENING", align=TA.MIDDLE_CENTER)
    ss = P(3650, 12130)
    msp.add_circle(ss, 70, dxfattribs={"layer": "ARCH-FIXTURE"})
    txt(msp, ss[0] - 120, ss[1] - 180, "Soil", h=125, layer="ARCH-FIXTURE", align=TA.MIDDLE_RIGHT)
    ac_pts = [P(3550, 14900), P(3850, 14900), P(3850, 15700), P(3550, 15700)]
    msp.add_lwpolyline(ac_pts, close=True, dxfattribs={"layer": "ARCH-FIXTURE"})
    txt(msp, (ac_pts[0][0] + ac_pts[2][0]) / 2, ac_pts[1][1] - 180, "AC", h=125, layer="ARCH-FIXTURE", align=TA.MIDDLE_CENTER)

    # Overall dimensions (native CAD DIMENSION entities)
    add_dim(msp, P(-880, 5385), P(-880, 8730), (P(-880, 5385)[0], P(-880, 5385)[1] + 550), angle=0)
    add_dim(msp, P(-880, 8730), P(-880, 17460), (P(-880, 8730)[0], P(-880, 8730)[1] + 550), angle=0)
    add_dim(msp, P(-880, 17460), P(3450, 17460), (P(-880, 17460)[0] + 650, P(-880, 17460)[1]), angle=90)
    add_dim(msp, P(-880, 5385), P(1350, 5385), (P(-880, 5385)[0] - 550, P(-880, 5385)[1]), angle=90)

    # Roof orientation & summary text block
    txt(msp, ox + 7500, oy + 9950, "NORTH / PARTY WALL (001 deg)", h=220, layer="ANNO", align=TA.MIDDLE_CENTER)
    txt(msp, ox + 7500, oy + 3250, "SOUTH / SIDE PASSAGE (181 deg)", h=220, layer="ANNO", align=TA.MIDDLE_CENTER)
    txt(msp, ox + 900, oy + 7200, "STREET", h=210, layer="ANNO", align=TA.MIDDLE_CENTER, rot=90)
    txt(msp, ox + 15000, oy + 7200, "GARDEN", h=210, layer="ANNO", align=TA.MIDDLE_CENTER, rot=90)

    # Bottom summary table on Sheet 1 (generous clearance above footer)
    sy = oy + 2550
    txt(msp, ox + 900, sy, "FLAT-ROOF CABLE SUMMARY (8x RS50S -> 4 PARALLEL PAIRS, 2 PANELS/MPPT, MAX 60 VDC!)", h=195, layer="ANNO-RED")
    for i, ps in enumerate(PAIR_SPECS):
        txt(msp, ox + 900, sy - 310 - i * 245,
            f"{ps['id']}:  {ps['desc']:<32s}   dX={ps['dx']} + dY={ps['dy']}  =  {ps['len']} mm (1-way)   |   x2 (+/-) = {ps['len']*2} mm",
            h=150, layer="ANNO")
    txt(msp, ox + 900, sy - 1340,
        f"TOTAL ROOF RUN:  {ROOF_SUM_1WAY} mm (11.33 m, 1-way)   |   x2 (+/-, 8 cables) = {ROOF_SUM_1WAY*2} mm (22.66 m exact)",
        h=160, layer="ANNO-RED")
    txt(msp, ox + 900, sy - 1630,
        "IMPORTANT: RS50S is 39.90 Voc -> MUST wire 2 panels in PARALLEL (NOT series!) using MC4 Y-splitters.",
        h=150, layer="ANNO-RED")


# =====================================================================
# SHEET 2: OPTION 1 — UNFOLDED EXTERIOR ELEVATION (OUTSIDE RUN)
# =====================================================================
def draw_sheet2(msp, ox, oy):
    sheet_frame(msp, ox, oy, 15000, 13000, 2,
                "OPTION 1 — UNFOLDED EXTERIOR ELEVATION (OUTSIDE ROUTE)",
                "east_E -> kitchen_K -> flank_F. RED cable = 16,780 mm outside (incl. drip loop) -> 400 mm wall core drill.")

    X0, Z0 = ox + 1800, oy + 1800
    def s_east(y): return X0 + (y - 7200)
    def s_kitch(x): return X0 + 1830 + (4650 - x)
    def s_flank(y): return X0 + 3030 + (y - 9030)
    def PZ(z): return Z0 + z

    # Paving + walls + plinth + fascia
    rect(msp, X0 - 400, PZ(-580), 12160, 280, "ARCH-PAVING", hatch_pat="ANSI31", hatch_scale=120)
    rect(msp, X0, PZ(-300), 1830, 6450, "ARCH-WALL")        # east_E
    rect(msp, X0 + 1830, PZ(-300), 1200, 6450, "ARCH-WALL") # kitchen_K
    rect(msp, X0 + 3030, PZ(-300), 8330, 9170, "ARCH-WALL") # flank_F
    rect(msp, X0, PZ(-300), 11360, 220, "ARCH-PAVING", hatch_pat="SOLID")  # black plinth
    rect(msp, X0 + 3030, PZ(8700), 8330, 170, "ARCH-ROOF")  # flat-roof edge trim

    # Corner fold dashed lines
    msp.add_line((X0 + 1830, PZ(-300)), (X0 + 1830, PZ(6800)), dxfattribs={"layer": "ARCH-FIXTURE", "linetype": "DASHED_STD"})
    msp.add_line((X0 + 3030, PZ(-300)), (X0 + 3030, PZ(9600)), dxfattribs={"layer": "ARCH-FIXTURE", "linetype": "DASHED_STD"})
    txt(msp, X0 + 1830, PZ(6950), "E/K CORNER\n(4650,9030)", h=130, layer="ARCH-FIXTURE", align=TA.MIDDLE_CENTER)
    txt(msp, X0 + 3030, PZ(9800), "K/F CORNER (3450,9030)", h=130, layer="ARCH-FIXTURE", align=TA.MIDDLE_CENTER)

    # Solar panels (south row P05-P08)
    for pidx in (5, 6, 7, 8):
        _, py, _ = panels_raw[pidx - 1][0]
        rect(msp, s_flank(py * 1000 - WIDTH * 500), PZ(8870), WIDTH * 1000, 400, "SOLAR-PANELS")
        txt(msp, s_flank(py * 1000), PZ(9070), f"P{pidx:02d}", h=150, layer="SOLAR-PANELS", align=TA.MIDDLE_CENTER)

    # Openings
    for oid, sfn, lbl in [
        ("d_back", s_kitch, "d_back"), ("w_gbath", s_kitch, "w_gbath"),
        ("w_wc", s_flank, "wc"), ("w_utility", s_flank, "w_utility"),
        ("w_dining_e_s", s_flank, "w_din_s"), ("w_dining_e_n", s_flank, "w_din_n"),
        ("w_yellow", s_flank, "w_yellow"), ("w_ensuite", s_flank, "ens"),
        ("w_purple", s_flank, "w_purple"), ("w_bath2", s_flank, "w_bath2"),
    ]:
        o = OPS[oid]
        coord = o["cx"] if oid in ("d_back", "w_gbath") else o["cy"]
        sx0, sx1 = sorted([sfn(coord - o["w"] / 2), sfn(coord + o["w"] / 2)])
        zt = o["z1"] + (600 if oid == "d_back" else 0)
        rect(msp, sx0, PZ(o["z0"]), sx1 - sx0, zt - o["z0"], "ARCH-OPENING")
        txt(msp, (sx0 + sx1) / 2, PZ((o["z0"] + zt) / 2), lbl, h=125, layer="ARCH-OPENING", align=TA.MIDDLE_CENTER)

    # Boiler flue (white), soil stack, 1F branch, AC twin conduit, AC condenser, security light
    rect(msp, s_east(8550) - 50, PZ(-300), 100, 2900, "ARCH-FIXTURE")
    txt(msp, s_east(8550) + 120, PZ(1150), "BOILER FLUE", h=110, layer="ARCH-FIXTURE", rot=90, align=TA.MIDDLE_LEFT)
    msp.add_line((s_flank(12130), PZ(-300)), (s_flank(12130), PZ(8870)), dxfattribs={"layer": "ARCH-FIXTURE"})
    msp.add_lwpolyline([(s_kitch(4250), PZ(3300)), (s_flank(9100), PZ(3300)), (s_flank(12070), PZ(3100))], dxfattribs={"layer": "ARCH-FIXTURE"})
    msp.add_lwpolyline([(s_flank(9030), PZ(6720)), (s_flank(11050), PZ(6720)), (s_flank(11050), PZ(3880)), (s_flank(14950), PZ(3880))], dxfattribs={"layer": "ARCH-FIXTURE"})
    rect(msp, s_flank(14900), PZ(3250), 800, 650, "ARCH-FIXTURE")
    msp.add_circle((s_flank(15200), PZ(3570)), 220, dxfattribs={"layer": "ARCH-FIXTURE"})
    txt(msp, s_flank(15300), PZ(4050), "AC UNIT", h=135, layer="ARCH-FIXTURE", align=TA.MIDDLE_CENTER)
    msp.add_circle((s_kitch(3950), PZ(3550)), 70, dxfattribs={"layer": "ARCH-FIXTURE"})

    # OPTION 1 RED CABLE ROUTE (heavy red LWPolyline)
    r1 = [
        (s_flank(DROP_Y), PZ(DROP_Z)),
        (s_flank(DROP_Y), PZ(OPT1_HZ)),
        (s_flank(9030), PZ(OPT1_HZ)),
        (s_kitch(4650), PZ(OPT1_HZ)),
        (s_east(OPT1_EY), PZ(OPT1_HZ)),
        (s_east(OPT1_EY), PZ(OPT1_ENTRY_Z)),
    ]
    cable_poly(msp, r1, width=90)
    msp.add_circle(r1[0], 140, dxfattribs={"layer": "SOLAR-CABLE"})
    msp.add_circle(r1[-1], 140, dxfattribs={"layer": "SOLAR-UNIT"})

    # Native CAD dimensions along route
    sd = s_flank(DROP_Y)
    se = s_east(OPT1_EY)
    add_dim(msp, (sd, PZ(OPT1_HZ)), (sd, PZ(DROP_Z)), (sd + 550, PZ(OPT1_HZ)), angle=90)
    add_dim(msp, (s_flank(9030), PZ(OPT1_HZ)), (sd, PZ(OPT1_HZ)), (sd, PZ(OPT1_HZ) - 480), angle=0)
    add_dim(msp, (s_kitch(4650), PZ(OPT1_HZ)), (s_kitch(3450), PZ(OPT1_HZ)), (s_kitch(3450), PZ(OPT1_HZ) - 700), angle=0)
    add_dim(msp, (se, PZ(OPT1_HZ)), (s_east(9030), PZ(OPT1_HZ)), (se, PZ(OPT1_HZ) + 450), angle=0)
    add_dim(msp, (se, PZ(OPT1_ENTRY_Z)), (se, PZ(OPT1_HZ)), (se - 450, PZ(OPT1_HZ)), angle=90)

    txt(msp, X0 - 300, PZ(8200), "WALL ENTRY (OPT 1):", h=150, layer="ANNO-RED", align=TA.MIDDLE_LEFT)
    txt(msp, X0 - 300, PZ(7900), "Core drill 400 mm @ Y=8050", h=135, layer="ANNO-RED", align=TA.MIDDLE_LEFT)
    txt(msp, X0 - 300, PZ(7620), "Z=-360 mm (50 mm below ceil)", h=135, layer="ANNO-RED", align=TA.MIDDLE_LEFT)
    msp.add_line((X0 + 850, PZ(7480)), r1[-1], dxfattribs={"layer": "ANNO-RED", "linetype": "DASHED_STD"})
    txt(msp, X0 + 915, PZ(6300), "east_E", h=170, layer="ANNO", align=TA.MIDDLE_CENTER)
    txt(msp, X0 + 2430, PZ(6300), "K", h=170, layer="ANNO", align=TA.MIDDLE_CENTER)
    txt(msp, X0 + 7200, PZ(9850), "flank_F (SOUTH ELEVATION)", h=190, layer="ANNO", align=TA.MIDDLE_CENTER)
    txt(msp, ox + 500, oy + 820,
        f"OPT 1 OUTSIDE SUBTOTAL = {O1_EXT_MM} mm (16.78 m) incl. 150 wrap + 150 saddles + 250 drip loop.",
        h=145, layer="ANNO-RED")
    txt(msp, ox + 500, oy + 530,
        f"Wall thickness = {O1_WALL_MM} mm.  Basement interior = {O1_BSMT_MM} mm.  TOTAL 1-WAY = {O1_1WAY_MM} mm (21.81 m).",
        h=145, layer="ANNO-RED")


# =====================================================================
# SHEET 3: OPTION 1 — BASEMENT PLAN, NORTH WALL ELEV & 400 mm WALL DETAIL
# =====================================================================
def draw_sheet3(msp, ox, oy):
    sheet_frame(msp, ox, oy, 13000, 13000, 3,
                "OPTION 1 — BASEMENT & 400 mm WALL ENTRY DETAIL",
                "E5000 Pro + BP5000 (460x559x355 mm, IP66, NO enclosure). RED inside basement = 4,630 mm.")

    # --- A. BASEMENT PLAN (top left) ---
    bp_x, bp_y = ox + 1200, oy + 6800
    def BP(x, y): return (bp_x + (x - 1250), bp_y + (y - 5190))

    # Outer walls with EXACT 400 mm east wall thickness!
    rect(msp, *BP(1250, 5190), 3000, 3540, "ARCH-WALL")
    rect(msp, *BP(4250, 5190), 400, 3540, "ARCH-WALL", hatch_pat="ANSI31", hatch_scale=120)
    txt(msp, *BP(4450, 6960), "east_E 400 mm WALL", h=125, layer="ANNO", rot=90, align=TA.MIDDLE_CENTER)

    # Fixtures
    rect(msp, *BP(3890, 8170), 340, 440, "ARCH-FIXTURE")
    txt(msp, *BP(4060, 8390), "BOILER", h=90, layer="ARCH-FIXTURE", rot=90, align=TA.MIDDLE_CENTER)
    msp.add_circle(BP(3930, 7200), 280, dxfattribs={"layer": "ARCH-FIXTURE"})
    txt(msp, *BP(3930, 7200), "CYL.", h=110, layer="ARCH-FIXTURE", align=TA.MIDDLE_CENTER)
    rect(msp, *BP(1250, 7980), 450, 600, "ARCH-FIXTURE")
    txt(msp, *BP(1475, 8280), "NETCAB", h=95, layer="ARCH-FIXTURE", rot=90, align=TA.MIDDLE_CENTER)
    rect(msp, *BP(1260, 6450), 290, 1480, "ARCH-FIXTURE")
    rect(msp, *BP(2070, 5200), 1800, 400, "ARCH-FIXTURE")
    txt(msp, *BP(2970, 5400), "STORAGE RACKS", h=110, layer="ARCH-FIXTURE", align=TA.MIDDLE_CENTER)

    # Anker SOLIX E5000 Pro + BP5000 (460 x 355 mm footprint, NO enclosure!)
    rect(msp, *BP(B_UNIT_X0, B_WALL_N - UNIT_D), UNIT_W, UNIT_D, "SOLAR-UNIT", hatch_pat="ANSI31", hatch_scale=60)
    txt(msp, *BP(B_UNIT_X0 + 230, B_WALL_N - 520), "SOLARBANK 4\n460x355 mm", h=110, layer="SOLAR-UNIT", align=TA.MIDDLE_CENTER)

    # RED cable through 400 mm wall -> N along east wall -> W along north wall -> unit PV port
    bp_route = [BP(EXT_WALL_E, OPT1_EY), BP(B_WALL_E, OPT1_EY), BP(B_WALL_E, B_RUN_NY), BP(B_PORT_X, B_RUN_NY)]
    cable_poly(msp, bp_route, width=50)
    msp.add_circle(BP(B_PORT_X, B_RUN_NY), 80, dxfattribs={"layer": "SOLAR-CABLE"})

    add_dim(msp, BP(B_WALL_E, OPT1_EY), BP(EXT_WALL_E, OPT1_EY), (BP(B_WALL_E, OPT1_EY)[0], BP(B_WALL_E, OPT1_EY)[1] - 420), angle=0)
    add_dim(msp, BP(B_WALL_E, OPT1_EY), BP(B_WALL_E, B_RUN_NY), (BP(EXT_WALL_E, OPT1_EY)[0] + 450, BP(B_WALL_E, OPT1_EY)[1]), angle=90)
    add_dim(msp, BP(B_PORT_X, B_RUN_NY), BP(B_WALL_E, B_RUN_NY), (BP(B_PORT_X, B_RUN_NY)[0], BP(B_WALL_E, B_WALL_N)[1] + 380), angle=0)
    txt(msp, *BP(2750, 4800), "A. BASEMENT PLAN (FLOOR Z=-2310 mm)", h=175, layer="ANNO", align=TA.MIDDLE_CENTER)

    # --- B. NORTH WALL ELEVATION (top right) ---
    be_x, be_y = ox + 7500, oy + 7600
    def BE(x, z): return (be_x + (x - 1250), be_y + (z - B_FLOOR_Z))

    rect(msp, *BE(1250, B_FLOOR_Z), 3000, 2000, "ARCH-WALL")
    rect(msp, *BE(4250, B_FLOOR_Z), 400, 2000, "ARCH-WALL", hatch_pat="ANSI31", hatch_scale=120)
    rect(msp, *BE(3890, -1410), 340, 720, "ARCH-FIXTURE")
    txt(msp, *BE(4060, -1050), "BOILER", h=95, layer="ARCH-FIXTURE", rot=90, align=TA.MIDDLE_CENTER)
    rect(msp, *BE(1250, -1090), 450, 500, "ARCH-FIXTURE")
    txt(msp, *BE(1475, -840), "NETCAB", h=90, layer="ARCH-FIXTURE", align=TA.MIDDLE_CENTER)

    # Anker stack (460 W x 559 H = BP5000 254 + E5000 Pro 305)
    rect(msp, *BE(B_UNIT_X0, B_FLOOR_Z), UNIT_W, 254, "SOLAR-UNIT")
    rect(msp, *BE(B_UNIT_X0, B_FLOOR_Z + 254), UNIT_W, 305, "SOLAR-UNIT")
    txt(msp, *BE(B_UNIT_X0 + 230, B_FLOOR_Z + 127), "BP5000", h=75, layer="SOLAR-UNIT", align=TA.MIDDLE_CENTER)
    txt(msp, *BE(B_UNIT_X0 + 230, B_FLOOR_Z + 407), "E5000", h=75, layer="SOLAR-UNIT", align=TA.MIDDLE_CENTER)

    be_route = [BE(EXT_WALL_E, OPT1_ENTRY_Z), BE(B_WALL_E, OPT1_ENTRY_Z), BE(B_PORT_X, OPT1_ENTRY_Z), BE(B_PORT_X, B_PORT_Z)]
    cable_poly(msp, be_route, width=45)
    msp.add_circle(BE(B_PORT_X, B_PORT_Z), 55, dxfattribs={"layer": "SOLAR-CABLE"})

    add_dim(msp, BE(B_PORT_X, OPT1_ENTRY_Z), BE(B_WALL_E, OPT1_ENTRY_Z), (BE(B_PORT_X, B_CEIL_Z)[0], BE(B_PORT_X, B_CEIL_Z)[1] + 320), angle=0)
    add_dim(msp, BE(B_PORT_X, B_PORT_Z), BE(B_PORT_X, OPT1_ENTRY_Z), (BE(B_UNIT_X0 + UNIT_W, B_PORT_Z)[0] + 300, BE(B_PORT_X, B_PORT_Z)[1]), angle=90)
    add_dim(msp, BE(B_WALL_E, B_CEIL_Z), BE(EXT_WALL_E, B_CEIL_Z), (BE(B_WALL_E, B_CEIL_Z)[0], BE(B_WALL_E, B_CEIL_Z)[1] + 320), angle=0)
    txt(msp, *BE(2900, -2780), "B. NORTH WALL ELEVATION (E5000 PRO + BP5000)", h=175, layer="ANNO", align=TA.MIDDLE_CENTER)

    # --- C. ENLARGED 1.8x WALL PENETRATION SECTION DETAIL (bottom, clean margins) ---
    SC = 1.8
    dx0, dy0 = ox + 4600, oy + 3250
    def W(dx, dz): return (dx0 + dx * SC, dy0 + dz * SC)

    # Paving outside (X >= 4650, Z = -300)
    rect(msp, *W(400, -550), 1150 * SC, 250 * SC, "ARCH-PAVING", hatch_pat="ANSI31", hatch_scale=85)
    # 100 mm external insulation (X = 4550..4650)
    rect(msp, *W(300, -680), 100 * SC, 1450 * SC, "ARCH-WALL", hatch_pat="DOTS", hatch_scale=110)
    # 280 mm masonry / retaining wall + 20 mm lining (X = 4250..4550)
    rect(msp, *W(0, -680), 300 * SC, 1450 * SC, "ARCH-WALL", hatch_pat="ANSI31", hatch_scale=110)
    # Basement ceiling slab (Z = -310..-100)
    rect(msp, *W(-900, -310), 900 * SC, 210 * SC, "ARCH-PAVING")

    # Core-drill sleeve + RED cable + exterior drip loop
    msp.add_line(W(-10, OPT1_ENTRY_Z + 35), W(410, OPT1_ENTRY_Z + 35), dxfattribs={"layer": "ARCH-OPENING"})
    msp.add_line(W(-10, OPT1_ENTRY_Z - 35), W(410, OPT1_ENTRY_Z - 35), dxfattribs={"layer": "ARCH-OPENING"})
    drip = [
        W(455, 720),
        W(455, -240),
        W(520, -290),   # bottom of exterior drip loop (250 mm allowance)
        W(465, -360),
        W(400, -360),
        W(0, -360),     # 400 mm through wall
        W(-780, -360),  # ceiling trunking inside basement
    ]
    cable_poly(msp, drip, width=48)

    add_dim(msp, W(0, 770), W(300, 770), W(0, 960), angle=0, dimstyle="SOLAR20")
    add_dim(msp, W(300, 770), W(400, 770), W(300, 960), angle=0, dimstyle="SOLAR20")
    add_dim(msp, W(0, -680), W(400, -680), W(0, -870), angle=0, dimstyle="SOLAR20")

    txt(msp, *W(-900, 260), "INTERIOR (BASEMENT)", h=135, layer="ANNO", align=TA.MIDDLE_LEFT)
    txt(msp, *W(-900, 50), "CEIL Z = -310 mm", h=125, layer="ARCH-FIXTURE", align=TA.MIDDLE_LEFT)
    txt(msp, *W(620, 420), "EXTERIOR (ALLEY)", h=135, layer="ANNO", align=TA.MIDDLE_LEFT)
    txt(msp, *W(620, 210), "PAVE Z = -300 mm", h=125, layer="ARCH-FIXTURE", align=TA.MIDDLE_LEFT)
    txt(msp, ox + 6500, oy + 1250, "C. WALL PENETRATION DETAIL (east_E: 300 MASONRY/LINING + 100 EWI = 400 mm)", h=165, layer="ANNO-RED", align=TA.MIDDLE_CENTER)

    # Breakdown line at bottom (clean spacing below detail)
    txt(msp, ox + 500, oy + 650,
        f"OPT 1 INTERIOR:  630 (E wall N) + 2500 (N wall W) + 1500 (drop to E5000 port) = {O1_BSMT_MM} mm (4.63 m)",
        h=145, layer="ANNO-RED")


# =====================================================================
# SHEET 4: OPTION 2 — SIDEWALK ROUTE (NO ENCLOSURE, IP66 STACK)
# =====================================================================
def draw_sheet4(msp, ox, oy):
    sheet_frame(msp, ox, oy, 14500, 13000, 4,
                "OPTION 2 — BOTTOM SIDEWALK (IP66, NO ENCLOSURE)",
                "E5000 Pro + BP5000 directly on paving (Z=-300). RED straight drop = 8,970 mm (1-way).")

    # --- A. FULL FLANK ELEVATION (left) ---
    X0, Z0 = ox + 1200, oy + 1800
    def FX(y): return X0 + (y - 9030)
    def FZ(z): return Z0 + z

    rect(msp, X0 - 300, FZ(-580), 8930, 280, "ARCH-PAVING", hatch_pat="ANSI31", hatch_scale=120)
    rect(msp, X0, FZ(-300), 8330, 9170, "ARCH-WALL")
    rect(msp, X0, FZ(-300), 8330, 220, "ARCH-PAVING", hatch_pat="SOLID")
    rect(msp, X0, FZ(8700), 8330, 170, "ARCH-ROOF")

    for pidx in (5, 6, 7, 8):
        _, py, _ = panels_raw[pidx - 1][0]
        rect(msp, FX(py * 1000 - WIDTH * 500), FZ(8870), WIDTH * 1000, 400, "SOLAR-PANELS")
        txt(msp, FX(py * 1000), FZ(9070), f"P{pidx:02d}", h=140, layer="SOLAR-PANELS", align=TA.MIDDLE_CENTER)

    for oid, lbl in [("w_wc", "wc"), ("w_utility", "w_util"), ("w_dining_e_s", "w_din_s"), ("w_dining_e_n", "w_din_n"),
                     ("w_yellow", "w_yellow"), ("w_ensuite", "ens"), ("w_purple", "w_purple"), ("w_bath2", "w_bath2")]:
        o = OPS[oid]
        rect(msp, FX(o["cy"] - o["w"] / 2), FZ(o["z0"]), o["w"], o["z1"] - o["z0"], "ARCH-OPENING")
        txt(msp, FX(o["cy"]), FZ((o["z0"] + o["z1"]) / 2), lbl, h=115, layer="ARCH-OPENING", align=TA.MIDDLE_CENTER)

    msp.add_line((FX(12130), FZ(-300)), (FX(12130), FZ(8870)), dxfattribs={"layer": "ARCH-FIXTURE"})
    msp.add_lwpolyline([(FX(9100), FZ(3300)), (FX(12070), FZ(3100))], dxfattribs={"layer": "ARCH-FIXTURE"})
    msp.add_lwpolyline([(FX(9030), FZ(6720)), (FX(11050), FZ(6720)), (FX(11050), FZ(3880)), (FX(14950), FZ(3880))], dxfattribs={"layer": "ARCH-FIXTURE"})
    rect(msp, FX(14900), FZ(3250), 800, 650, "ARCH-FIXTURE")
    msp.add_circle((FX(15200), FZ(3570)), 220, dxfattribs={"layer": "ARCH-FIXTURE"})
    txt(msp, FX(15300), FZ(4050), "AC UNIT", h=125, layer="ARCH-FIXTURE", align=TA.MIDDLE_CENTER)

    # Weatherproof Anker stack on paving (460 W x 559 H, NO enclosure!)
    rect(msp, FX(OPT2_UNIT_Y0), FZ(PAVE_Z), UNIT_W, 254, "SOLAR-UNIT")
    rect(msp, FX(OPT2_UNIT_Y0), FZ(PAVE_Z + 254), UNIT_W, 305, "SOLAR-UNIT")

    # Straight RED cable drop
    cable_poly(msp, [(FX(DROP_Y), FZ(DROP_Z)), (FX(DROP_Y), FZ(OPT2_PORT_Z))], width=90)
    msp.add_circle((FX(DROP_Y), FZ(DROP_Z)), 140, dxfattribs={"layer": "SOLAR-CABLE"})
    msp.add_circle((FX(DROP_Y), FZ(OPT2_PORT_Z)), 120, dxfattribs={"layer": "SOLAR-CABLE"})

    add_dim(msp, (FX(DROP_Y), FZ(OPT2_PORT_Z)), (FX(DROP_Y), FZ(DROP_Z)), (FX(DROP_Y) + 600, FZ(OPT2_PORT_Z)), angle=90)
    add_dim(msp, (FX(12890), FZ(7400)), (FX(DROP_Y), FZ(7400)), (FX(12890), FZ(7400)), angle=0)
    txt(msp, FX(13200), FZ(9850), "A. FULL FLANK ELEVATION (flank_F)", h=180, layer="ANNO", align=TA.MIDDLE_CENTER)

    # --- B. CLOSE-UP DETAIL (1.0x actual mm at right, clean margins) ---
    SC = 1.0
    zx0, zy0 = ox + 10100, oy + 4600
    def ZX(y): return zx0 + (y - 12600) * SC
    def ZZ(z): return zy0 + z * SC

    rect(msp, ZX(12600), ZZ(-580), 4000, 280, "ARCH-PAVING", hatch_pat="ANSI31", hatch_scale=90)
    rect(msp, ZX(12600), ZZ(-300), 4000, 4600, "ARCH-WALL")
    rect(msp, ZX(12600), ZZ(-300), 4000, 220, "ARCH-PAVING", hatch_pat="SOLID")

    for oid, lbl in [("w_dining_e_s", "w_din_s"), ("w_dining_e_n", "w_din_n")]:
        o = OPS[oid]
        rect(msp, ZX(o["cy"] - o["w"] / 2), ZZ(o["z0"]), o["w"], o["z1"] - o["z0"], "ARCH-OPENING")
        txt(msp, ZX(o["cy"]), ZZ((o["z0"] + o["z1"]) / 2 + 120), lbl, h=95, layer="ARCH-OPENING", align=TA.MIDDLE_CENTER)
        txt(msp, ZX(o["cy"]), ZZ((o["z0"] + o["z1"]) / 2 - 120), "1100..2270", h=75, layer="ARCH-OPENING", align=TA.MIDDLE_CENTER)

    msp.add_line((ZX(12600), ZZ(3880)), (ZX(14950), ZZ(3880)), dxfattribs={"layer": "ARCH-FIXTURE"})
    rect(msp, ZX(14900), ZZ(3250), 800, 650, "ARCH-FIXTURE")
    msp.add_circle((ZX(15200), ZZ(3570)), 220, dxfattribs={"layer": "ARCH-FIXTURE"})
    txt(msp, ZX(15300), ZZ(3060), "AC CONDENSER", h=95, layer="ARCH-FIXTURE", align=TA.MIDDLE_CENTER)
    txt(msp, ZX(15300), ZZ(2880), "Z 3250..3900", h=85, layer="ARCH-FIXTURE", align=TA.MIDDLE_CENTER)

    # E5000 Pro + BP5000 stack (exact 460 x 559 mm, IP66 weatherproof, NO enclosure)
    rect(msp, ZX(OPT2_UNIT_Y0), ZZ(PAVE_Z), UNIT_W, 254, "SOLAR-UNIT")
    rect(msp, ZX(OPT2_UNIT_Y0), ZZ(PAVE_Z + 254), UNIT_W, 305, "SOLAR-UNIT")
    txt(msp, ZX(OPT2_UNIT_Y0 + 230), ZZ(PAVE_Z + 127), "BP5000 (254 H)", h=70, layer="SOLAR-UNIT", align=TA.MIDDLE_CENTER)
    txt(msp, ZX(OPT2_UNIT_Y0 + 230), ZZ(PAVE_Z + 407), "E5000 PRO (305 H)", h=65, layer="SOLAR-UNIT", align=TA.MIDDLE_CENTER)
    txt(msp, ZX(OPT2_UNIT_Y0 + 230), ZZ(-880), "460W x 559H x 355D (92 kg, IP66)", h=105, layer="SOLAR-UNIT", align=TA.MIDDLE_CENTER)
    txt(msp, ZX(OPT2_UNIT_Y0 + 230), ZZ(-1080), "NO ENCLOSURE NEEDED", h=105, layer="SOLAR-UNIT", align=TA.MIDDLE_CENTER)

    cable_poly(msp, [(ZX(DROP_Y), ZZ(4300)), (ZX(DROP_Y), ZZ(OPT2_PORT_Z))], width=75)
    msp.add_circle((ZX(DROP_Y), ZZ(OPT2_PORT_Z)), 80, dxfattribs={"layer": "SOLAR-CABLE"})

    add_dim(msp, (ZX(13280), ZZ(1650)), (ZX(DROP_Y), ZZ(1650)), (ZX(13280), ZZ(1650)), angle=0)
    add_dim(msp, (ZX(DROP_Y), ZZ(2650)), (ZX(14900), ZZ(2650)), (ZX(DROP_Y), ZZ(2650)), angle=0)
    add_dim(msp, (ZX(OPT2_UNIT_Y0 + UNIT_W), ZZ(PAVE_Z)), (ZX(OPT2_UNIT_Y0 + UNIT_W), ZZ(PAVE_Z + UNIT_H)),
            (ZX(OPT2_UNIT_Y0 + UNIT_W) + 320, ZZ(PAVE_Z)), angle=90)
    add_dim(msp, (ZX(OPT2_UNIT_Y0), ZZ(PAVE_Z)), (ZX(OPT2_UNIT_Y0 + UNIT_W), ZZ(PAVE_Z)),
            (ZX(OPT2_UNIT_Y0), ZZ(PAVE_Z) - 350), angle=0)
    txt(msp, ZX(14600), ZZ(-1420), "B. SIDEWALK CLOSE-UP (1:1 TRUE MM)", h=160, layer="ANNO", align=TA.MIDDLE_CENTER)

    txt(msp, ox + 600, oy + 780,
        f"OPTION 2 BREAKDOWN:  150 mm (fascia wrap) + 8720 mm (Z 8870 -> +150 port) + 100 mm (AC saddle) = {O2_1WAY_MM} mm (8.97 m, 1-way).",
        h=160, layer="ANNO-RED")


# =====================================================================
# SHEET 5: ESTIMATION SCHEDULE, SPECS & PARALLEL VOLTAGE-DROP WARNING
# =====================================================================
def draw_sheet5(msp, ox, oy):
    sheet_frame(msp, ox, oy, 15500, 13000, 5,
                "CABLE ESTIMATION SCHEDULE & ANKER SOLIX E5000 PRO SPECS",
                "Complete BOM for 4 parallel PV pairs (8 single-core DC cables) — Option 1 vs Option 2.")

    xL = ox + 650
    y = oy + 11400

    def line_item(txt_left, val1, val2, col="ANNO", h=185):
        nonlocal y
        txt(msp, xL, y, txt_left, h=h, layer=col)
        txt(msp, xL + 8400, y, val1, h=h, layer=col, align=TA.MIDDLE_RIGHT)
        txt(msp, xL + 11400, y, val2, h=h, layer=col, align=TA.MIDDLE_RIGHT)
        y -= 340

    # Header bar
    rect(msp, xL - 100, y - 160, 14200, 420, "FRAME")
    line_item("ITEM / MEASUREMENT SEGMENT", "OPTION 1: BASEMENT", "OPTION 2: SIDEWALK", col="ANNO", h=200)
    y -= 60

    line_item("Roof Pair 1: P01+P05 parallel (1-way)", "4.20 m", "4.20 m")
    line_item("Roof Pair 2: P02+P06 parallel (1-way)", "2.73 m", "2.73 m")
    line_item("Roof Pair 3: P03+P07 parallel (1-way)", "1.15 m", "1.15 m")
    line_item("Roof Pair 4: P04+P08 parallel (1-way)", "3.25 m", "3.25 m")
    line_item("Roof subtotal (sum x2 for +/-, 8 conductors)", "22.66 m", "22.66 m", col="ANNO")
    y -= 60
    msp.add_line((xL - 100, y + 190), (xL + 14100, y + 190), dxfattribs={"layer": "ARCH-FIXTURE"})

    line_item("Outside route (drop edge -> wall/unit, 1-way)", f"{O1_EXT_MM/1000:.2f} m", f"{O2_1WAY_MM/1000:.2f} m")
    line_item("east_E wall thickness (100 EWI + 300 masonry)", f"{O1_WALL_MM/1000:.2f} m", "0.00 m (no drill)")
    line_item("Basement interior (E+N+drop to port, 1-way)", f"{O1_BSMT_MM/1000:.2f} m", "0.00 m (outdoor)")
    line_item("TOTAL 1-WAY ROUTE (drop edge -> PV port)", f"{O1_1WAY_MM/1000:.2f} m", f"{O2_1WAY_MM/1000:.2f} m", col="ANNO-RED", h=195)
    line_item("Route subtotal (x8 single-core conductors)", f"{O1_1WAY_MM*8/1000:.1f} m", f"{O2_1WAY_MM*8/1000:.1f} m")
    y -= 60
    msp.add_line((xL - 100, y + 190), (xL + 14100, y + 190), dxfattribs={"layer": "ARCH-FIXTURE"})

    line_item("EXACT MEASURED — Full panels -> PV port", f"{T1['exact_full']:.1f} m", f"{T2['exact_full']:.1f} m", h=195)
    line_item("+ Slack, drip loops & terminations", "+12.0 m (1.5 m/ea)", "+8.0 m (1.0 m/ea)")
    line_item("+ 10% cutting & routing contingency", f"+{T1['with_10']-T1['with_slack']:.1f} m", f"+{T2['with_10']-T2['with_slack']:.1f} m")
    line_item("ESTIMATED TOTAL (Full 4 parallel pairs)", f"{T1['with_10']:.1f} m", f"{T2['with_10']:.1f} m", col="ANNO-RED", h=205)
    y -= 45
    rect(msp, xL - 100, y - 165, 14200, 355, "SOLAR-CABLE")
    line_item("RECOMMENDED BUY (single-core PV cable)", "250 m", "125 m", col="ANNO-RED", h=210)
    y -= 45
    line_item("Drop-edge only (excl. roof, incl. slack+10%)", f"{T1['edge_10']:.1f} m (buy 210+)", f"{T2['edge_10']:.1f} m (buy 100 m)", col="ARCH-FIXTURE", h=170)

    # Electrical & Hardware Specs Box
    y -= 260
    rect(msp, xL - 100, oy + 700, 14200, y - (oy + 550), "SOLAR-UNIT")
    ey = y - 350
    txt(msp, xL + 150, ey, "CRITICAL ELECTRICAL WARNING — E5000 PRO + 8x RS50S", h=205, layer="ANNO-RED")
    notes = [
        ("• Unit stack (IP66 weatherproof, NO enclosure): E5000 Pro 460x305x355 (50 kg) + BP5000 460x254x332.5 (42 kg).", "ANNO"),
        ("  Combined height = 559 mm, total weight = 92 kg. PV port height approx. 450 mm above unit base.", "ANNO"),
        ("• PV input specs: 4x MPPT | 16–50 VDC MPPT range | 60 VDC MAX | 36 A max / 45 A Isc per MPPT.", "ANNO"),
        ("• RS50S (500 W) STC: Vmp = 33.18 V | Imp = 15.07 A | Voc = 39.90 V | Isc = 15.93 A | 1961x1134x30 mm.", "ANNO"),
        ("• PARALLEL WIRING MANDATORY: 2x RS50S in series = 79.8 Voc > 60 V MAX (DAMAGES MPPT!).", "ANNO-RED"),
        ("  Wire 2 panels in PARALLEL per MPPT -> 33.18 Vmp, 30.14 Imp (31.86 Isc < 45 A max).", "ANNO-RED"),
        ("• VOLTAGE DROP @ 30.14 A (Cu 20 C, rho=0.0172 ohm*mm2/m, combining pairs on roof):", "ANNO"),
        ("    Opt 1 (24.6 m 1-way / 49.3 m loop): 4mm2=19.2% | 6mm2=12.8% | 10mm2=7.7% | 16mm2=4.8%", "ANNO-RED"),
        ("    Opt 2 (11.8 m 1-way / 23.6 m loop): 4mm2=9.2%  | 6mm2=6.1%  | 10mm2=3.7%", "ANNO"),
        ("• Alt: 8 separate panel pairs (15.07 A ea) -> halves % drop, doubles cable (500 m Opt 1 / 250 m Opt 2).", "ANNO"),
        ("• Hardware: 4x MC4 Y-splitter pairs + 8x MC4 plug sets + H1Z2Z2-K UV cable + 50x50 mm UV trunking.", "ANNO"),
        ("• Option 2 still needs a separate AC / smart-meter feed to house CU. Confirm with installer.", "ANNO"),
    ]
    for i, (s, lyr) in enumerate(notes):
        txt(msp, xL + 150, ey - 360 - i * 285, s, h=145, layer=lyr)


def main():
    doc = new_doc()
    msp = doc.modelspace()
    draw_sheet1(msp, 0, 0)
    draw_sheet2(msp, 19500, 0)
    draw_sheet3(msp, 37500, 0)
    draw_sheet4(msp, 53500, 0)
    draw_sheet5(msp, 71000, 0)
    OUT_DXF.parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(str(OUT_DXF))
    print(f"DXF OK: {OUT_DXF} ({OUT_DXF.stat().st_size / 1024:.1f} KB)")
    print(f"OPT1: ext={O1_EXT_MM}mm + wall={O1_WALL_MM}mm + bsmt={O1_BSMT_MM}mm = {O1_1WAY_MM}mm | full w/buf={T1['with_10']:.1f}m -> BUY 250m")
    print(f"OPT2: 1-way={O2_1WAY_MM}mm | full w/buf={T2['with_10']:.1f}m -> BUY 125m")


if __name__ == "__main__":
    main()
