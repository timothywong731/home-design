# Flat roof and south-facing solar study

28 December 2026 · Concept design · Dimensions in metres

## What the footage establishes

The rear addition and stair dormer form an L. The ridge, sloping Velux roof, neighbours and garden building are outside the array. The owner identifies the shared wall as north. The side passage is south. The model's historical labels such as “east flank” refer to drawing axes. Use +Y towards the garden at an estimated 091° true and +X towards the passage at 181°. The array turns 1° from the house axes to target 180°. Confirm the bearing on site.

The local building and parcel axes support this approximation after allowing for grid convergence. The phone compass readings point in a different direction and were discarded. Map checks used [OS OpenMap Local](https://www.ordnancesurvey.co.uk/products/os-open-map-local) and [HM Land Registry INSPIRE](https://use-land-property-data.service.gov.uk/datasets/inspire/download). Contains OS data © Crown copyright and database right 2026 and HM Land Registry data © Crown copyright and database right 2026. Indicative boundaries only.

| Item | Model | Evidence and limits |
|---|---|---|
| Rear deck | 4.33 across × 8.73 along, 37.80 m² | Existing exterior width from RECONCILE3. The length runs from the return at Y 8.73 to the fascia at 17.46. No new tape scale. |
| Dormer | 2.23 × 3.345, 7.46 m² | Gross area before the skylight and shared wall. Its exposed return to the passage is 4.33 − 2.23 = 2.10. |
| Party wall | 0.23 wide, 0.50 high, 0.10 flashing | Reserve a continuous 0.33 strip including the chimney haunch. Assumed clear rear width 4.00. |
| Skylight | 0.90 opening, 1.04 outer glass, 0.72 clear centre | Interior film 165431998 at 10.5 and 20.6 seconds. Rectifying the ceiling square gives clear-to-frame side ratios 0.80 and 0.78. The wall gap is about 0.17–0.20 of the opening, consistent with the earlier 0.15 offset to within 0.04. Retain the opening and allow roughly ±0.10 in its size. |
| Aerial | X 0.15, Y 10.70, 0.96 square base, 2.0 mast | About 0.70 from the flashing toe to the mast and 1.97 from the inside corner towards the garden. Allow at least ±0.20 across, ±0.35 along and ±0.15 on the side of the base. Four slabs in a 2 × 2 arrangement are an interpretation. |

Exterior film 163020582 at 10–26 and 37–41 seconds shows the folded felt edge, gutter return and dogleg outlet, black cheek, parapet, aerial and cable. In the 164519713 and 164539241 stills, a perspective fit used the two gutter directions, roof corners, parapet, mast vertical and square base. At 2,000 pixels image width the 2.10 return spans about 1,115 and 1,041 pixels. The front of the base spans about 154 and 164 pixels further away. After correcting for perspective, the fitted base sides were 0.95 and 0.97, or 0.45–0.46 of the return. The fitted centres were 1.92 and 1.99 beyond the corner. These fits share the house scale and length prior. They cannot certify the footprint. A shallow roof fall could materially change the estimates.

## Capacity

The [RS50S](https://www.ankersolix.com/uk/products/a5553411?variant=53715820839248) measures 1,961 × 1,134 × 30 mm and weighs 28 kg. [Anker lists the RS50S as compatible](https://www.ankersolix.com/de/products/b5605341) with the [B5605341 mount](https://www.ankersolix.com/uk/products/b5605341?variant=53447840694608). The [mount angle specification](https://www.ankersolix.com/fr/products/b5605341) gives a 20° panel slope and 120° bracket angle. The model uses the UK beam lengths of 866.4 and 470 mm. Rail spacing, bolt positions, channel profiles, panel cells and mounting height are illustrative.

Each landscape module projects 1.961 × (1.134 cos 20° + 0.030 sin 20°) = 1.961 × 1.076. Its low edge faces south. The model allows no overhang. The cable can pass below the panels, clear of the assumed rails. Its route and the foot positions need checking together.

**Twelve is the geometric maximum for these inputs.** In true east/north coordinates relative to (0, 8.73), draw east–west lines 0.46, 1.51 and 2.55 south of the origin. No gap between successive lines or to the outer north/south limits can accommodate a panel depth. Each panel therefore crosses a line along its full 1.961 length. The two southern lines each cross 8.731 of deck, enough for four. The skylight and aerial divide the northern line into 0.925, 2.870 and 6.281, enough for zero, one and three. The model attains 4 + 4 + 4. Restricting panels to the rectangular rear deck removes panel 01 and reduces the bound to eleven.

| Model | Capacity | Panel mass only | Closest roof edge | Closest aerial base | Closest skylight |
|---|---:|---:|---:|---:|---:|
| Three rows of four | 6.0 kWp | 336 kg | 133 mm | 149 mm | 415 mm |
| Two rows of three | 3.0 kWp | 168 kg | 396 mm | 448 mm | 447 mm |

The tight layout leaves 44 mm between the closest ends. A shift in the base comparable to the measurement uncertainty could invalidate the layout. The renders show a due-south sun at 38.5° elevation. A 388 mm rise casts about 488 mm of shadow on a level roof at that angle. The tight rows leave 154–164 mm, so the two rows behind receive partial shade even then. The six-panel comparison allows 664 mm between the aligned rows. Its spacing is illustrative. Neither option has been optimised for annual yield.

Before ordering, have a competent installer survey both deck extents, the returns, upstands, drains, clearances to the aerial and glass, and the cable from the base to the edge. Verify safe access, wind uplift, support and anchor loads, panel hole pattern, waterproofing and electrical design. The [installation guide](https://manuals.plus/m/e1ab695bc68adee6340f28f29d1f2f0148ad9482cec7113173ceeb6be45689f7_optim.pdf) shows expansion fixings. Their suitability for this roof is unknown. The aerial blocks do not establish that the roof can support PV ballast. Check [building regulations](https://www.planningportal.co.uk/permission/common-projects/solar-panels/building-regulations/) and [planning requirements](https://www.planningportal.co.uk/permission/common-projects/solar-panels/planning-permission-solar-equipment-mounted-on-a-house-or-a-block-of-flats-or-on-a-building/) separately.

## Rebuild locally

The house and viewer represent existing conditions. The solar proposals are separate files. Use Blender 5.1 from the repository root.

```powershell
$B = 'C:\Program Files\Blender Foundation\Blender 5.1\blender.exe'
& $B -b --factory-startup --python-exit-code 1 --python blender/build.py -- --save build/roof/existing.blend --device CPU
& $B -b --factory-startup build/roof/existing.blend --python-exit-code 1 --python blender/solar.py
python tools/plan/roof.py
```

Open `build/roof/roof-study.pdf` for dimensioned plans, `capacity.blend` for twelve panels or `spaced.blend` for six. The Blender files use the repository's textures. Keep them in their build directory.
