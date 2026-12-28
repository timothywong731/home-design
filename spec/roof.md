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
| Ten, staggered towards the garden | 5.0 kWp | 280 kg | 207 mm | 139 mm | 447 mm |
| Eight, stepped northern row | 4.0 kWp | 224 kg | 256 mm | 139 mm | 447 mm |
| Two rows of three | 3.0 kWp | 168 kg | 396 mm | 448 mm | 447 mm |

The tight layout leaves 44 mm between the closest ends. A shift in the base comparable to the measurement uncertainty could invalidate the layout. The renders show a due-south sun at 38.5° elevation. A 388 mm rise casts about 488 mm of shadow on a level roof at that angle. The tight rows leave 154–164 mm, so the two rows behind receive partial shade even then. The six-panel comparison allows 664 mm between the aligned rows. These are four specific placements. Only the geometric count bound has been proved.

Before ordering, have a competent installer survey both deck extents, the returns, upstands, drains, clearances to the aerial and glass, and the cable from the base to the edge. Verify safe access, wind uplift, support and anchor loads, panel hole pattern, waterproofing and electrical design. The [installation guide](https://manuals.plus/m/e1ab695bc68adee6340f28f29d1f2f0148ad9482cec7113173ceeb6be45689f7_optim.pdf) shows expansion fixings. Their suitability for this roof is unknown. The aerial blocks do not establish that the roof can support PV ballast. Check [building regulations](https://www.planningportal.co.uk/permission/common-projects/solar-panels/building-regulations/) and [planning requirements](https://www.planningportal.co.uk/permission/common-projects/solar-panels/planning-permission-solar-equipment-mounted-on-a-house-or-a-block-of-flats-or-on-a-building/) separately.

## Solar calculator

Open Solar in the walkthrough or append `?solar=1`. Choose a layout, then select a month, day and time or play the day. The compass rotates with the view. Its gold line shows the sun path with the zenith at the centre. The live shadows and cloud-dependent brightness illustrate conditions at the roof. View on house frames the selected panels in the full walkthrough, which keeps its baked lighting. Clear the walkthrough checkbox to restore the existing roof.

| Panels | Mean AC kWh/year | Lowest to highest year | Annual shading loss | December / June kWh |
|---:|---:|---:|---:|---:|
| 12 | 5,746 | 5,332–6,089 | 7.5% | 118 / 811 |
| 10 | 4,832 | 4,481–5,117 | 6.7% | 103 / 672 |
| 8 | 4,049 | 3,747–4,285 | 2.3% | 92 / 550 |
| 6 | 3,066 | 2,836–3,246 | 1.3% | 70 / 414 |

These outputs assume 14% other losses and no inverter cap. Eight panels produce about 70% of the twelve-panel total with roughly twice the setback from the deck edge. The aerial base clearance still needs checking. The ten-panel option adds about 783 kWh/year over eight but has two closely spaced triples.

* Weather data adapted from [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api), ERA5 from the Copernicus Climate Change Service, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The West London reference point has an elevation of 29 m. Hourly irradiance includes the effects of clouds. Air temperature, wind and cloud are interpolated at mid-hour. Radiation is shifted from the reporting hour to the preceding interval. The 2015–2024 sample excludes leap days, giving ten comparable years of 8,760 hours. The range describes weather variation only.
* [NOAA solar equations](https://gml.noaa.gov/grad/solcalc/solareqns.PDF) give a sun vector at each hourly midpoint in GMT. Direct normal irradiance is projected onto the 20° glass. Blender casts rays from 16 × 12 points per module against all module faces and the tall exterior meshes including the neighbouring masses, roof, parapet, aerial and stack. We use 384 incidence-weighted sky directions for isotropic diffuse light and 0.20 reflectance for the ground. The 3D shadow map illustrates this separately from the numerical calculation.
* Wind is scaled from 10 m to 8.87 m roof height plus 0.25 m using a power-law exponent of 0.22. The [Faiman model](https://pvlib-python.readthedocs.io/en/stable/reference/generated/pvlib.temperature.faiman.html) estimates module temperature as air temperature plus plane irradiance divided by (25 + 6.84 × wind speed in m/s). Assumed power coefficient −0.30%/°C relative to 25 °C. Array power scales with mean irradiance and temperature. Partial shade across individual cells, strings and bypass diodes can cause additional loss.
* The browser applies other losses and then clips each historical hour to the optional AC limit before averaging. Shading loss compares pre-clipping generation with the same unobstructed system. The chart for a calendar day averages the same hours across ten years. Sub-hourly clipping, tree growth, distant obstructions, snow, degradation and site-specific wind are unresolved. These estimates have no calibration against measured generation.

## Battery and savings

Open `?solar=cost` to start with the [Anker UK eight-panel offer](https://www.ankersolix.com/uk/products/ae103?o_c=&s_installService=HIGB00000&s_main=BE1032Z3&s_panel=BUNDLE-A5553412-8&varId=53468034597200). On 28 December 2026 the configurator showed £3,798 for the Solarbank 4 E5000 Pro, one BP5000 and eight RS50S panels, plus £899 for standard hardwiring. Four [two-panel flat mounts](https://www.ankersolix.com/uk/products/b5605341?variant=53447840694608) at £79 bring this to £5,013 before fitting, extra cables and site work. Sale prices, multi-buy eligibility and availability can change. The browser uses a fixed snapshot.

| Included BP5000s | No panels | 2 | 4 | 6 | 8 |
|---|---:|---:|---:|---:|---:|
| 0 | £1,599 | £2,049 | £2,299 | £2,599 | £2,899 |
| 1 | £2,898 | £3,198 | £3,398 | £3,598 | £3,798 |

The pricing and lifetime calculations adapt the smart-home calculator. For each of 72 combinations the model compares one bundle plus [single panels or pairs](https://www.ankersolix.com/uk/products/a5553411?variant=53715820839248) and [expansion batteries](https://www.ankersolix.com/uk/products/ae1033z1-85-uk-pps). Where buying one spare panel costs less, the roof shows only the number in use. Override the kit quote separately per combination. Installation and extras apply to every combination. Counts between the four illustrated layouts use subsets with their own ray tests. Check the electrical design, especially for small arrays and more than eight panels.

The example uses 4,100 kWh/year at 26p/kWh with a winter-weighted morning and evening pattern. Exports earn zero until a rate is entered. Check eligibility and terms with the supplier under the [Smart Export Guarantee](https://www.ofgem.gov.uk/environmental-and-social-schemes/smart-export-guarantee-seg). To replay private usage, load a full year of smart-home half-hourly CSV data or save its local `/api/battery?aspect=0&tilt=20` JSON response. Complete JSON import rates are optional. The browser aligns UTC month/day/time, omits 29 February, fills a missing day in a rolling leap year from the following day and rescales to the requested annual total. Data stays in memory in the current tab.

The controller prioritises demand, charging, then export. It splits each weather hour equally and replays the same demand profile over each of ten historical years starting at reserve. All panels share the array's mean illumination. Each of four solar inputs clips at 1.25 kW before other losses. Battery charging can capture surplus above the shared 2.5 kW AC limit. The rate for charging storage is assumed to be 2.5 kW. The optional cheap window charges from the grid between midnight and 05:00 GMT if the rate spread covers round-trip losses. File tariffs price solar-led dispatch without predictive arbitrage. No battery exports. Generation charts show array potential separately from this dispatch.

Savings compare net variable bills against the same tariff without the kit. Standing charges cancel. Payback interpolates the year when undiscounted cash flow recovers cost. Discounted net benefit subtracts upfront cost from the present value of savings. The model attributes solar savings to a reference system without storage at the same output cap, then applies separate annual fade factors to solar and incremental storage benefits. This is a financial approximation. It excludes replacements, repairs, finance and changes in household use.

## Rebuild locally

The house represents existing conditions. Solar proposals load separately. Use Blender 5.1 from the repository root. The yield script downloads the weather once to `build/solar/era5.json` and writes the study model and hourly series to `docs/assets`.

```powershell
$B = 'C:\Program Files\Blender Foundation\Blender 5.1\blender.exe'
& $B -b --factory-startup --python-exit-code 1 --python blender/build.py -- --save build/roof/existing.blend --device CPU
& $B -b --factory-startup build/roof/existing.blend --python-exit-code 1 --python blender/solar.py
& $B -b --factory-startup build/roof/existing.blend --python-exit-code 1 --python blender/solar_yield.py
python tools/plan/roof.py
Copy-Item build/roof/roof-study.pdf docs/assets/roof-study.pdf
node docs/test/solar-cost.test.mjs
node docs/test/e2e.mjs --only solar
node tools/gate/test_gate.mjs
```

Open `build/roof/roof-study.pdf` for dimensioned plans. In the same directory, `capacity.blend`, `ten.blend`, `eight.blend` and `spaced.blend` contain the twelve, ten, eight and six-panel layouts respectively. The Blender files use the repository's textures. Keep them in their build directory.
